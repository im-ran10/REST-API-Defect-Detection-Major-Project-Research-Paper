#!/usr/bin/env python3
"""D62 review tooling (researcher side; system code never imports this).

  endpoints  --root BUG_REPLICATION_DIR --project P [--project P2 ...] --out endpoints.json
             Copies each defect's "Triggering Endpoints" section (and its Description and Triggering Behavior text,
             for the evidence packages) out of the benchmark's replication READMEs. Mechanical: no judgement.
             FIREWALL: for held-out projects run this only after the methodology freeze, by the validator; it prints
             counts only.
  inventory  --root BUG_REPLICATION_DIR --project P   counts and SHA-256 of the defect IDs only (pre-registration)
  select     --calls calls.jsonl --endpoints endpoints.json --base-path /prefix --out DIR
             Execution scope (D64): per defect, the suites containing at least one request step that may reach one of
             its triggering endpoints (every step of every test; whole suite kept; no outcome used; arm-blind).
             Writes plan-select-<defect>.txt (for run-suites --only) and selection-log.jsonl (every suite, reason).
  attribute  --blinded blinded-D.jsonl --endpoints endpoints.json --base-path /prefix [--expect-count N
             --expect-sha256 H] --out attribution-D.jsonl
             Primary criterion (D62): Attributed / Not attributed / Inconclusive per candidate. Paths are normalised
             (base path, one leading API-version segment) and then matched segment by segment, exactly.
  group      --blinded blinded-D.jsonl [...] --attribution attribution-D.jsonl [...] --endpoints endpoints.json
             [--expect-count N --expect-sha256 H] --out DIR
             Evidence groups: candidates merge only if every element of the identity is identical (defect; for
             every step up to the last failing one: method, auth, path, query, non-volatile headers, canonical body; every failing
             assertion; the buggy and the patched observed values). Writes groups.jsonl (members, for the analysis)
             and review_sheet.csv (one row per group, for the reviewers; no arm, seed, strategy or candidate ID).
  expand     --groups DIR/groups.jsonl --coder1 c1.csv --coder2 c2.csv --out verdicts.jsonl
             Group verdicts of the two reviewers -> per-candidate rows; Confirmed only if both say Confirmed.
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import urllib.parse
from collections import Counter

VERDICTS = ["Confirmed", "Related", "Unrelated", "Spurious", "Inconclusive"]


def kappa(a, b):
    """Cohen's kappa over the five verdicts."""
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in VERDICTS)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def read_csv(path):
    """Tolerant reader for reviewer output: BOM or Windows code page, code fences, heading case."""
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    lines = [line for line in text.splitlines() if line.strip() and not line.strip().startswith("```")]
    return [{(k or "").strip().strip('"').lower(): (v or "").strip() for k, v in r.items() if k is not None}
            for r in csv.DictReader(lines)]
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")

# ------------------------------------------------------------------ README extraction (mechanical)

_ENDPOINTS = re.compile(r"^#+[^\n]*triggering[^\n]*endpoint[^\n]*$(.*?)(?=^#+\s|\Z)", re.S | re.M | re.I)
_DESCRIPTION = re.compile(r"^#+\s*description\s*:?\s*$(.*?)(?=^#+\s|\Z)", re.S | re.M | re.I)
_BEHAVIOUR = re.compile(r"^##\s[^\n]*triggering[^\n]*behaviou?r[^\n]*$(.*?)(?=^##\s|\Z)", re.S | re.M | re.I)


def parse_endpoint(text):
    """First path in `text`, with an optional HTTP method just before it: `GET /a/{id}?x=1`, `http://host/base/a/{id}`
    or `/a/{id} - note` -> {"method": "GET"|None, "path": "/a/{id}"}; None if the text holds no path."""
    m = re.search(r"(?:\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+)?([a-z][a-z0-9+.-]*://[^\s`]+|/[^\s`]*)", text, re.I)
    if not m:
        return None
    method, t = (m.group(1) or "").upper() or None, m.group(2)
    if "://" in t:
        t = urllib.parse.urlsplit(t).path or "/"
    t = t.split("?")[0].split("#")[0].rstrip(".,;:)")
    return {"method": method, "path": t} if len(t) > 1 else None


def extract(readme):
    out = {"endpoints": [], "description": "", "behaviour": ""}
    m = _ENDPOINTS.search(readme)
    if m:
        items = []
        for line in m.group(1).splitlines():
            line = line.strip()
            if not line:
                continue
            ticks = re.findall(r"`([^`\n]+)`", line)
            if ticks:
                items.extend(ticks)
            elif re.match(r"^([-*+]|\d+[.)])\s+", line):       # bullet without backticks
                items.append(re.sub(r"^([-*+]|\d+[.)])\s+", "", line))
            elif re.match(r"^(/|[a-z][a-z0-9+.-]*://|(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/)", line, re.I):
                items.append(line)                               # bare path line
        for item in items:
            e = parse_endpoint(item)
            if e and e not in out["endpoints"]:
                out["endpoints"].append(e)
    d = _DESCRIPTION.search(readme)
    if d:
        out["description"] = d.group(1).strip()[:1500]
    b = _BEHAVIOUR.search(readme)
    if b:
        out["behaviour"] = b.group(1).strip()[:2500]
    return out


def inventory_sha256(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def check_inventory(eps, expect_count=None, expect_sha256=None):
    """The endpoints file must cover exactly the pre-registered defect inventory (count and SHA-256 of sorted IDs)."""
    if expect_count is not None and len(eps) != expect_count:
        raise SystemExit(f"inventory: {len(eps)} defects, expected {expect_count}")
    if expect_sha256 and inventory_sha256(eps) != expect_sha256:
        raise SystemExit("inventory: defect IDs differ from the pre-registered inventory (SHA-256 mismatch)")


def cmd_endpoints(a):
    res = {}
    for proj in a.project:
        pdir = os.path.join(a.root, proj)
        for d in sorted(os.listdir(pdir)):
            readme = os.path.join(pdir, d, "README.md")
            if "#" in d and os.path.isfile(readme):
                with open(readme, encoding="utf-8", errors="replace") as f:
                    res[d] = extract(f.read())
    check_inventory(res, a.expect_count, a.expect_sha256)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    n = Counter(len(v["endpoints"]) > 0 for v in res.values())
    print(f"defects {len(res)} | with at least one endpoint {n[True]} | without {n[False]} -> {a.out}")


def cmd_inventory(a):
    """Counts and SHA-256 of the sorted defect IDs (folder names); prints no ID. Safe before the freeze."""
    for proj in a.project:
        ids = [d for d in os.listdir(os.path.join(a.root, proj)) if "#" in d
               and os.path.isfile(os.path.join(a.root, proj, d, "README.md"))]
        print(f"{proj}: {len(ids)} defects, SHA-256 of sorted IDs {inventory_sha256(ids)}")


# ------------------------------------------------------------------ attribution (primary criterion)

def _segs(p):
    return [s for s in p.split("/") if s]


def _is_param(seg):
    return bool(re.fullmatch(r"\{[^}]*\}|<[^>]*>|:[A-Za-z_]\w*", seg))


_VERSION_SEG = re.compile(r"v\d+(\.\d+){0,3}|\{(api_?)?version\}", re.I)


def normalise(path, base_path=""):
    """Explicit normalisation, applied identically to README paths and request paths: (1) remove the target's base
    path if the path starts with it; (2) split off one leading API-version segment (v2, v4.0.0, {version}).
    Returns (version or None, remaining segments). Nothing else is removed."""
    segs = _segs(urllib.parse.unquote(path))
    base = _segs(base_path)
    if base and segs[:len(base)] == base:
        segs = segs[len(base):]
    version = None
    if segs and _VERSION_SEG.fullmatch(segs[0]):
        version, segs = segs[0].lower(), segs[1:]
    return version, segs


def path_matches(endpoint_path, url_path, base_path=""):
    """Exact segment-by-segment match after `normalise`; a template segment matches exactly one segment. If both
    paths carry a concrete API version, the versions must be equal (v2 never matches v3.1); a version on one side
    only (e.g. the base path already holds it) is ignored."""
    (ev, e), (uv, u) = normalise(endpoint_path, base_path), normalise(url_path, base_path)
    if ev and uv and not ev.startswith("{") and ev != uv:
        return False
    return len(e) == len(u) and all(_is_param(x) or x == y for x, y in zip(e, u))


# Pre-registered, defect-independent list of non-diagnostic targets (D62 safeguard). A failing check on one of these
# shows a version or environment difference, not a defect; it makes the candidate Inconclusive, never Attributed.
NON_DIAGNOSTIC_FIELDS = {
    "version", "apiversion", "api_version", "minapiversion", "min_api_version", "goversion", "go_version",
    "gitcommit", "git_commit", "commit", "build", "buildtime", "build_time", "builddate", "build_date", "built",
    "buildnumber", "release", "kernelversion", "kernel_version", "osversion", "os_version", "uptime",
    "servertime", "server_time", "requestid", "request_id", "traceid", "trace_id",
}
NON_DIAGNOSTIC_HEADERS = {
    "date", "server", "etag", "last-modified", "age", "expires", "x-request-id", "x-trace-id", "x-runtime",
    "x-powered-by", "api-version", "libpod-api-version", "x-api-version", "docker-experimental", "content-length",
}


def diagnostic(spec):
    """False if the assertion only checks a non-diagnostic field or header."""
    t = (spec or {}).get("type")
    if t == "body":
        names = re.findall(r"\.([A-Za-z0-9_@$-]+)", spec.get("path") or "")
        return not names or names[-1].lower() not in NON_DIAGNOSTIC_FIELDS
    if t == "header":
        return (spec.get("name") or "").lower() not in NON_DIAGNOSTIC_HEADERS
    return True


def request_path(url):
    return urllib.parse.unquote(urllib.parse.urlsplit(url).path)


def _spec(rec, step, index):
    steps = (rec.get("test") or {}).get("steps") or []
    lst = steps[step - 1].get("assertions", []) if step and 0 < step <= len(steps) else []
    return lst[index] if index is not None and 0 <= index < len(lst) else None


def attribute(rec, endpoints, base_path=""):
    entry = endpoints.get(rec.get("defect"))
    if entry is None:
        raise SystemExit(f"defect {rec.get('defect')!r} is missing from the endpoints file (inventory error)")
    if not entry.get("endpoints"):
        return "Inconclusive", "defect lists no triggering endpoint"
    fails = rec.get("failingAssertions") or []
    if not fails:
        return "Inconclusive", "no failing assertion recorded"
    steps = {s.get("step"): s for s in rec.get("buggyExchange") or []}
    resolved, non_diagnostic = False, False
    for f in sorted(fails, key=lambda x: (x.get("step", 0), x.get("index", 0))):
        req = (steps.get(f.get("step")) or {}).get("request") or {}
        if not req.get("url"):
            continue
        resolved = True
        method, path = (req.get("method") or "").upper(), request_path(req["url"])
        hit = next((e for e in entry["endpoints"] if (e["method"] is None or e["method"] == method)
                    and path_matches(e["path"], path, base_path)), None)
        if hit is None:
            continue
        spec = _spec(rec, f.get("step"), f.get("index")) or {"type": f.get("type")}
        if diagnostic(spec):
            return "Attributed", f"step {f.get('step')}: {method} {path} matches {hit['path']}"
        non_diagnostic = True
    if non_diagnostic:
        return "Inconclusive", "failing check at the endpoint targets only non-diagnostic fields"
    if not resolved:
        return "Inconclusive", "failing step has no recorded request"
    return "Not attributed", "no failing step matches a triggering endpoint"


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def cmd_attribute(a):
    with open(a.endpoints, encoding="utf-8") as f:
        eps = json.load(f)
    check_inventory(eps, a.expect_count, a.expect_sha256)
    rows = []
    for rec in read_jsonl(a.blinded):
        outcome, reason = attribute(rec, eps, a.base_path)
        rows.append({"candidateId": rec["candidateId"], "defect": rec["defect"], "attribution": outcome,
                     "reason": reason})
    with open(a.out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print("attribution", dict(Counter(r["attribution"] for r in rows)), "->", a.out)


# ------------------------------------------------------------------ execution scope (D64)

def _template_segment_param(seg):
    return _is_param(seg) or "${" in seg


def step_may_match(endpoint, step, base_path=""):
    """Suite selection (D64): can this generated step's request reach the endpoint? Same normalisation as `path_matches`;
    a template or variable segment on either side may match any one segment (conservative: never drops a suite that
    could send the request). Returns True, False, or None when the step's path cannot be resolved statically."""
    path = step.get("path")
    if not isinstance(path, str) or not path.strip() or re.fullmatch(r"\$\{[^}]*\}", path.strip()):
        return None
    if endpoint["method"] is not None and (step.get("method") or "").upper() != endpoint["method"]:
        return False
    (ev, e), (sv, s) = normalise(endpoint["path"], base_path), normalise(path.split("?")[0], base_path)
    if ev and sv and not ev.startswith("{") and not sv.startswith("{") and ev != sv:
        return False
    return len(e) == len(s) and all(_is_param(x) or _template_segment_param(y) or x == y for x, y in zip(e, s))


def select_suite(call, entry, base_path=""):
    """(selected, reason). Looks at every request step of every test in the suite; uses no outcome."""
    if not ((call.get("validation") or {}).get("schemaValid")):
        return False, "schema-invalid suite (never executed)"
    try:
        tests = json.loads(call.get("response") or "{}").get("tests") or []
    except ValueError:
        return False, "unparsable suite (never executed)"
    unresolved = None
    for ti, test in enumerate(tests):
        for si, step in enumerate(test.get("steps") or [], start=1):
            for e in entry.get("endpoints", []):
                m = step_may_match(e, step, base_path)
                if m:
                    return True, f"test {ti} step {si} {(step.get('method') or '').upper()} {step.get('path')} ~ {e['path']}"
                if m is None and unresolved is None:
                    unresolved = f"test {ti} step {si} path not statically resolvable (kept)"
    if unresolved:
        return True, unresolved
    if not entry.get("endpoints"):
        return False, "defect lists no triggering endpoint"
    return False, "no step matches a triggering endpoint"


def cmd_select(a):
    with open(a.endpoints, encoding="utf-8") as f:
        eps = json.load(f)
    check_inventory(eps, a.expect_count, a.expect_sha256)
    calls = read_jsonl(a.calls)
    os.makedirs(a.out, exist_ok=True)
    total, by_arm = Counter(), Counter()
    with open(os.path.join(a.out, "selection-log.jsonl"), "w", encoding="utf-8") as log:
        for defect in sorted(eps):
            chosen = []
            for c in calls:
                ok, reason = select_suite(c, eps[defect], a.base_path)
                log.write(json.dumps({"defect": defect, "callId": c.get("callId"), "selected": ok, "reason": reason}) + "\n")
                if ok:
                    chosen.append(c["callId"])
                    by_arm[c.get("arm", "?")] += 1
            safe = re.sub(r"[^A-Za-z0-9_.-]", "_", defect)
            with open(os.path.join(a.out, f"plan-select-{safe}.txt"), "w", encoding="utf-8") as f:
                f.writelines(cid + "\n" for cid in chosen)
            total[defect] = len(chosen)
    valid = sum(1 for c in calls if (c.get("validation") or {}).get("schemaValid"))
    print(json.dumps({"suites": len(calls), "schema_valid": valid, "defects": len(total),
                      "selected_suites_per_defect": dict(total), "selected_by_arm_all_defects": dict(sorted(by_arm.items())),
                      "selected_total": sum(total.values()),
                      "exhaustive_total": valid * len(total)}))


# ------------------------------------------------------------------ evidence groups

def json_path(doc, path):
    """Subset used by the DSL: $.name, [n], [*]. Returns the list of matched values (empty if none)."""
    cur = [doc]
    for name, idx in re.findall(r"\.([A-Za-z0-9_@$-]+)|\[([0-9]+|\*)\]", path[1:] if path.startswith("$") else path):
        nxt = []
        for c in cur:
            if name:
                if isinstance(c, dict) and name in c:
                    nxt.append(c[name])
            elif idx == "*":
                if isinstance(c, list):
                    nxt.extend(c)
                elif isinstance(c, dict):
                    nxt.extend(c.values())
            elif isinstance(c, list) and int(idx) < len(c):
                nxt.append(c[int(idx)])
        cur = nxt
    return cur


def _body(resp):
    try:
        return json.loads(resp.get("body") or "")
    except ValueError:
        return None


def _canonical(text):
    if text is None:
        return None
    try:
        return json.dumps(json.loads(text), sort_keys=True, separators=(",", ":"))
    except ValueError:
        return text


def observed(assertion_spec, exchange_step, assertion_index):
    """What the version showed for this assertion: status, body value(s), header, or the evaluator's detail."""
    resp = (exchange_step or {}).get("response") or {}
    t = assertion_spec.get("type")
    if t == "status":
        return resp.get("status")
    if t == "body":
        body = _body(resp)
        return "non-JSON body" if body is None else json_path(body, assertion_spec.get("path", "$"))
    if t == "header":
        name = (assertion_spec.get("name") or "").lower()
        return next((v for k, v in (resp.get("headers") or {}).items() if k.lower() == name), None)
    for r in (exchange_step or {}).get("assertions") or []:
        if r.get("index") == assertion_index:
            return r.get("detail")
    return None


# Request headers left out of the grouping identity: set per run, by the client or by the auth mode (recorded separately)
VOLATILE_HEADERS = {"authorization", "cookie", "date", "user-agent", "content-length", "host", "connection",
                    "accept-encoding", "x-request-id", "x-trace-id", "idempotency-key", "dolapikey", "xc-auth",
                    "xc-token", "x-api-key"}


def _headers(req):
    return sorted((k.lower(), v) for k, v in (req.get("headers") or {}).items()
                  if k.lower() not in VOLATILE_HEADERS and not str(v).startswith("(not sent"))


def identity(rec):
    """Every element a reviewer's verdict could depend on; two candidates share a group only if all are equal."""
    fails = rec.get("failingAssertions") or []
    last = max((f.get("step", 0) for f in fails), default=0)
    bsteps = {s.get("step"): s for s in rec.get("buggyExchange") or []}
    psteps = {s.get("step"): s for s in rec.get("patchedExchange") or []}
    requests = []
    for n in range(1, last + 1):
        req = (bsteps.get(n) or {}).get("request") or {}
        u = urllib.parse.urlsplit(req.get("url") or "")
        requests.append({"method": (req.get("method") or "").upper(), "auth": req.get("auth"),
                         "path": urllib.parse.unquote(u.path), "query": u.query, "headers": _headers(req),
                         "body": _canonical(req.get("body"))})
    failing = []
    for f in sorted(fails, key=lambda x: (x.get("step", 0), x.get("index", 0))):
        step, idx = f.get("step"), f.get("index")
        spec = _spec(rec, step, idx) or {"type": f.get("type"), "op": f.get("op")}
        failing.append({"step": step, "assertion": spec,
                        "buggy": observed(spec, bsteps.get(step), idx),
                        "patched": observed(spec, psteps.get(step), idx)})
    return {"defect": rec.get("defect"), "requests": requests, "failing": failing}


def group_key(ident):
    return "G-" + hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()[:12]


def _excerpt(resp, limit=600):
    body = (resp or {}).get("body") or ""
    return body if len(body) <= limit else body[:limit] + " ...[cut]"


def build_groups(blinded, attribution):
    groups = {}
    for rec in blinded:
        ident = identity(rec)
        gid = group_key(ident)
        g = groups.setdefault(gid, {"groupId": gid, "defect": rec["defect"], "identity": ident, "members": [],
                                    "attribution": set(), "example": rec})
        g["members"].append(rec["candidateId"])
        if rec["candidateId"] not in attribution:
            raise SystemExit(f"candidate {rec['candidateId']} has no attribution record")
        g["attribution"].add(attribution[rec["candidateId"]])
    for g in groups.values():
        # identical requests and failures always get the same attribution; anything else is a tool error
        if len(g["attribution"]) != 1:
            raise SystemExit(f"group {g['groupId']} mixes attributions {sorted(g['attribution'])}")
        g["attribution"] = g["attribution"].pop()
    return groups


SHEET_COLUMNS = ["groupId", "defect", "defect_description", "triggering_behaviour", "triggering_endpoints",
                 "requests", "failing_assertions", "buggy_status", "patched_status", "buggy_body_excerpt",
                 "patched_body_excerpt", "candidates_in_group"]


def sheet_row(g, eps):
    ex, ident = g["example"], g["identity"]
    entry = eps.get(g["defect"], {})
    last = max((f["step"] or 0 for f in ident["failing"]), default=0)
    b = {s.get("step"): s for s in ex.get("buggyExchange") or []}.get(last, {})
    p = {s.get("step"): s for s in ex.get("patchedExchange") or []}.get(last, {})
    return {
        "groupId": g["groupId"],
        "defect": g["defect"],
        "defect_description": entry.get("description", ""),
        "triggering_behaviour": entry.get("behaviour", ""),
        "triggering_endpoints": "; ".join((e["method"] + " " if e["method"] else "") + e["path"]
                                          for e in entry.get("endpoints", [])),
        "requests": json.dumps(ident["requests"], ensure_ascii=False),
        "failing_assertions": json.dumps(ident["failing"], ensure_ascii=False),
        "buggy_status": (b.get("response") or {}).get("status"),
        "patched_status": (p.get("response") or {}).get("status"),
        "buggy_body_excerpt": _excerpt(b.get("response")),
        "patched_body_excerpt": _excerpt(p.get("response")),
        "candidates_in_group": len(g["members"]),
    }


def cmd_group(a):
    with open(a.endpoints, encoding="utf-8") as f:
        eps = json.load(f)
    check_inventory(eps, a.expect_count, a.expect_sha256)
    blinded = [r for path in a.blinded for r in read_jsonl(path)]
    attribution = {r["candidateId"]: r["attribution"] for path in a.attribution for r in read_jsonl(path)}
    unknown = sorted({r["defect"] for r in blinded} - set(eps))
    if unknown:
        raise SystemExit(f"defects missing from the endpoints file: {unknown}")
    groups = build_groups(blinded, attribution)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "groups.jsonl"), "w", encoding="utf-8") as f:
        for g in groups.values():
            f.write(json.dumps({k: g[k] for k in ("groupId", "defect", "attribution", "members", "identity")}) + "\n")
    order = list(groups.values())
    random.Random(a.seed).shuffle(order)
    with open(os.path.join(a.out, "review_sheet.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SHEET_COLUMNS)
        w.writeheader()
        for g in order:
            w.writerow(sheet_row(g, eps))
    print(f"candidates {len(blinded)} -> evidence groups {len(groups)} | attribution of groups "
          f"{dict(Counter(g['attribution'] for g in groups.values()))} -> {a.out}")


# ------------------------------------------------------------------ verdicts

def expand(groups, c1, c2):
    rows, a, b = [], [], []
    for g in groups:
        v1, v2 = c1.get(g["groupId"]), c2.get(g["groupId"])
        if v1 not in VERDICTS or v2 not in VERDICTS:
            raise SystemExit(f"group {g['groupId']}: missing or unknown verdict ({v1!r}, {v2!r})")
        a.append(v1)
        b.append(v2)
        for cid in g["members"]:
            rows.append({"candidateId": cid, "groupId": g["groupId"], "defect": g["defect"],
                         "attribution": g["attribution"], "reviewer1": v1, "reviewer2": v2,
                         "confirmedByBoth": v1 == v2 == "Confirmed",
                         "confirmedOrRelatedByBoth": v1 in ("Confirmed", "Related") and v2 in ("Confirmed", "Related")})
    return rows, kappa(a, b), sum(x != y for x, y in zip(a, b))


def _verdicts(path):
    out = {}
    for r in read_csv(path):
        gid = r.get("groupid", "")
        v = r.get("verdict", "").capitalize()
        out[gid] = v
    return out


def cmd_expand(a):
    groups = read_jsonl(a.groups)
    rows, k, dis = expand(groups, _verdicts(a.coder1), _verdicts(a.coder2))
    with open(a.out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print(json.dumps({"groups": len(groups), "candidates": len(rows), "kappa_groups": k, "disagreements": dis,
                      "confirmedByBoth_candidates": sum(r["confirmedByBoth"] for r in rows)}))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("endpoints")
    e.add_argument("--root", required=True)
    e.add_argument("--project", action="append", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--expect-count", type=int)
    e.add_argument("--expect-sha256")
    t = sub.add_parser("attribute")
    t.add_argument("--blinded", required=True)
    t.add_argument("--endpoints", required=True)
    t.add_argument("--base-path", required=True, help="path of the target's baseUrl, e.g. /restcountries/rest ('' if none)")
    t.add_argument("--expect-count", type=int)
    t.add_argument("--expect-sha256")
    t.add_argument("--out", required=True)
    g = sub.add_parser("group")
    g.add_argument("--blinded", action="append", required=True)
    g.add_argument("--attribution", action="append", required=True)
    g.add_argument("--endpoints", required=True)
    g.add_argument("--seed", type=int, default=20261129, help="row order of the review sheet")
    g.add_argument("--expect-count", type=int)
    g.add_argument("--expect-sha256")
    g.add_argument("--out", required=True)
    x = sub.add_parser("expand")
    x.add_argument("--groups", required=True)
    x.add_argument("--coder1", required=True)
    x.add_argument("--coder2", required=True)
    x.add_argument("--out", required=True)
    sl = sub.add_parser("select")
    sl.add_argument("--calls", required=True, help="calls.jsonl of the generation run")
    sl.add_argument("--endpoints", required=True)
    sl.add_argument("--base-path", required=True)
    sl.add_argument("--expect-count", type=int)
    sl.add_argument("--expect-sha256")
    sl.add_argument("--out", required=True)
    v = sub.add_parser("inventory")
    v.add_argument("--root", required=True)
    v.add_argument("--project", action="append", required=True)
    a = p.parse_args(argv)
    {"endpoints": cmd_endpoints, "attribute": cmd_attribute, "group": cmd_group, "expand": cmd_expand,
     "inventory": cmd_inventory, "select": cmd_select}[a.cmd](a)


if __name__ == "__main__":
    main()
