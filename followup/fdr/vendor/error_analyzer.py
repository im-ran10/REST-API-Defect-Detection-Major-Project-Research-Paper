# Failure diagnosis: first-match over the seven categories, (1) -> (7).
import re

CATEGORIES = (
    "missing_dependency",
    "malformed_parameter",
    "unsatisfied_constraint",
    "stale_state",
    "auth_issue",
    "unsupported_method_route",
    "server_side",
)
# The repair repertoire each category admits (Section 3.5, actions (a)-(f)).
COMPATIBLE_ACTIONS = {
    "missing_dependency": ("prerequisite_insertion", "sequence_reordering",
                           "resource_reconstruction"),
    "malformed_parameter": ("value_substitution", "constrained_mutation"),
    "unsatisfied_constraint": ("constrained_mutation", "value_substitution"),
    "stale_state": ("resource_reconstruction", "prerequisite_insertion"),
    "auth_issue": ("value_substitution",),
    "unsupported_method_route": ("negative_context_avoidance",),
    "server_side": (),
}

_MISSING_DEP = ("not found", "does not exist", "unknown id", "no such",
                "referenced entity", "foreign key")
_STALE = ("expired", "gone", "stale", "already deleted", "no longer available",
          "version conflict", "outdated")
_CONSTRAINT = ("must be", "must not", "at least", "at most", "too short", "too long",
               "out of range", "not allowed", "invalid value", "violates")
_MALFORMED = ("cannot deserialize", "malformed", "not a valid", "parse error",
              "invalid format", "expected type", "json parse", "unexpected token")


class ErrorAnalyzer:
    """Assigns exactly one category to a failed request."""

    def __init__(self, config=None):
        self.config = config or {}

    def analyze(self, response, request, graph=None):
        """`graph` is the dependency graph, used only as the third evidence source."""
        status = int(response.get("status_code", 0) or 0)
        text = _text(response).lower()
        category = self._classify(status, text, request, graph)
        return {
            "category": category,
            "index": CATEGORIES.index(category) + 1,
            "status_code": status,
            "actions": COMPATIBLE_ACTIONS[category],
            "repairable": category != "server_side",
            "evidence": self._evidence(status, text, request, graph),
        }

    def _classify(self, status, text, request, graph):
        if status >= 500:
            return "server_side"                       # (7)
        if status in (401, 403):
            return "auth_issue"                        # (5)

        # (1) missing dependency: the body names an absent prerequisite, or the graph
        # says this parameter has a producer that has not been exercised in this run.
        if _any(text, _MISSING_DEP) or _unsatisfied_producer(request, graph):
            return "missing_dependency"
        # (4) stale state: the resource did exist; it is gone or has moved on.
        if status in (409, 410) or _any(text, _STALE):
            return "stale_state"
        # (2) malformed parameter: syntactically wrong for its declared type.
        if _any(text, _MALFORMED):
            return "malformed_parameter"
        # (3) unsatisfied constraint: well-formed but outside the declared domain.
        if status == 422 or _any(text, _CONSTRAINT) or _names_constraint(text):
            return "unsatisfied_constraint"
        # (6) the route or verb is simply not exposed.
        if status in (404, 405) and not _has_path_params(request):
            return "unsupported_method_route"
        if status == 400:
            # A bare 400 with no usable body is not diagnosable; (7) rather than guess.
            return "malformed_parameter" if text.strip() else "server_side"
        if status == 404:
            return "missing_dependency" if _has_path_params(request) \
                else "unsupported_method_route"
        return "server_side"

    def _evidence(self, status, text, request, graph):
        return {
            "status_code": status,
            "body_keywords": [k for k in (_MISSING_DEP + _STALE + _CONSTRAINT
                                          + _MALFORMED) if k in text][:4],
            "producer_edge_unsatisfied": _unsatisfied_producer(request, graph),
        }


def _text(response):
    body = response.get("body")
    if isinstance(body, str):
        return body
    if isinstance(body, dict):
        return " ".join(str(v) for v in body.values()
                        if isinstance(v, (str, int, float)))
    return str(response.get("raw_body") or "")


def _any(text, markers):
    return any(m in text for m in markers)


def _names_constraint(text):
    return re.search(r"\b(minLength|maxLength|pattern|enum|maximum|minimum)\b",
                     text, re.I) is not None


def _has_path_params(request):
    return bool(request.get("path_params"))


def _unsatisfied_producer(request, graph):
    """Third evidence source: a producer edge exists but was not exercised recently."""
    if graph is None:
        return False
    try:
        for name in (request.get("path_params") or {}):
            producers = graph.producers_of(name)
            if producers and not any(graph.was_exercised(p) for p in producers):
                return True
    except AttributeError:
        return False
    return False
