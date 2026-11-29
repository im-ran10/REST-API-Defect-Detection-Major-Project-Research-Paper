"""Tests for review.py (D62). Run: python3 -m unittest analysis/review/test_review.py"""
import copy
import csv
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review  # noqa: E402

README = """## Restcountries#235

## Description
The API returns the outdated capital name.

## GitHub Issue URL

[x](https://example.org/issues/235)

## Triggering Endpoints:

* `/v2/alpha/{code}`
* `GET http://localhost:8080/restcountries/rest/v2/name/{name}?fullText=true`

## Triggering Behavior:

**Step 1.** Query the country

```bash
# a comment inside a code block
curl -s http://localhost:8080/restcountries/rest/v2/alpha/UKR
```
"""

ENDPOINTS = {"rc#1": {"endpoints": [{"method": None, "path": "/v2/alpha/{code}"},
                                    {"method": "POST", "path": "/v2/items"}],
                      "description": "d", "behaviour": "b"},
             "rc#2": {"endpoints": [], "description": "", "behaviour": ""}}


def write(path, text, encoding="utf-8"):
    with open(path, "w", encoding=encoding) as f:
        f.write(text)


def step(n, method, url, status, body, assertions=(), req_body=None, auth="default"):
    req = {"method": method, "url": url, "auth": auth, "headers": {}}
    if req_body is not None:
        req["body"] = req_body
    return {"step": n, "request": req, "response": {"status": status, "headers": {}, "body": body},
            "assertions": list(assertions)}


def candidate(cid="K-1", defect="rc#1", method="GET", url="http://h/rest/v2/alpha/UKR", buggy='{"capital":"Kiev"}',
              patched='{"capital":"Kyiv"}', query_value="Kyiv", req_body=None):
    spec = {"type": "body", "path": "$.capital", "op": "equals", "value": query_value}
    return {
        "candidateId": cid, "defect": defect, "testSha256": "x",
        "test": {"steps": [{"method": method, "path": "/v2/alpha/{code}", "assertions": [spec]}]},
        "failingAssertions": [{"index": 0, "type": "body", "op": "equals", "passed": False, "detail": "d", "step": 1}],
        "buggyExchange": [step(1, method, url, 200, buggy,
                               [{"index": 0, "type": "body", "op": "equals", "passed": False, "detail": "d"}], req_body)],
        "patchedExchange": [step(1, method, url, 200, patched,
                                 [{"index": 0, "type": "body", "op": "equals", "passed": True, "detail": "ok"}],
                                 req_body)],
    }


class Extract(unittest.TestCase):
    def test_sections(self):
        e = review.extract(README)
        self.assertEqual(e["endpoints"], [{"method": None, "path": "/v2/alpha/{code}"},
                                          {"method": "GET", "path": "/restcountries/rest/v2/name/{name}"}])
        self.assertIn("outdated capital", e["description"])
        self.assertIn("curl", e["behaviour"])          # code-block comment line does not end the section

    def test_no_section(self):
        self.assertEqual(review.extract("## Description\nx\n")["endpoints"], [])

    def test_parse(self):
        self.assertIsNone(review.parse_endpoint("jq .capital"))
        self.assertEqual(review.parse_endpoint("delete /a/b"), {"method": "DELETE", "path": "/a/b"})
        self.assertEqual(review.parse_endpoint("/a/b?x=1"), {"method": None, "path": "/a/b"})
        self.assertEqual(review.parse_endpoint("/products/{id} - update"), {"method": None, "path": "/products/{id}"})

    def test_plain_bullets(self):                          # Dolibarr READMEs list paths without backticks
        e = review.extract("## Triggering Endpoints\n\n-   /products\n    \n - /products/{id}\n\n## **Triggering Behavior**\nx\n")
        self.assertEqual([x["path"] for x in e["endpoints"]], ["/products", "/products/{id}"])
        bare = review.extract("## Triggering Endpoints\n\n/tickets\nPOST /tickets/{id}/messages\nsee below\n## Triggering Behavior\n")
        self.assertEqual(bare["endpoints"], [{"method": None, "path": "/tickets"},
                                             {"method": "POST", "path": "/tickets/{id}/messages"}])


class Attribution(unittest.TestCase):
    def test_normalise_and_exact_match(self):
        m = review.path_matches
        self.assertTrue(m("/v2/alpha/{code}", "/restcountries/rest/v2/alpha/UKR", "/restcountries/rest"))
        self.assertTrue(m("/restcountries/rest/v2/alpha/{code}", "/restcountries/rest/v2/alpha/UKR", "/restcountries/rest"))
        self.assertTrue(m("/v4.0.0/libpod/containers/{name}/json", "/v4.0.0/libpod/containers/abc/json", "/v4.0.0"))
        self.assertTrue(m("/libpod/containers/{name}/json", "/v4.0.0/libpod/containers/abc/json", "/v4.0.0"))
        self.assertTrue(m("/{version}/libpod/info", "/v4.0.0/libpod/info", "/v4.0.0"))
        self.assertTrue(m("/x/:id", "/x/7"))
        self.assertFalse(m("/v2/alpha/{code}", "/restcountries/rest/v2/alpha", "/restcountries/rest"))
        self.assertFalse(m("/v2/alpha/{code}", "/restcountries/rest/v2/alpha/UKR/extra", "/restcountries/rest"))

    def test_no_false_suffix_matches(self):
        m = review.path_matches
        self.assertFalse(m("/json", "/v4.0.0/libpod/containers/abc/json", "/v4.0.0"))
        self.assertFalse(m("/containers/{name}/json", "/v4.0.0/libpod/containers/abc/json", "/v4.0.0"))   # libpod/ vs compat
        self.assertFalse(m("/alpha/{code}", "/restcountries/rest/v2/region/alpha/UKR", "/restcountries/rest"))
        self.assertFalse(m("/products/{id}", "/api/index.php/thirdparties/5/products/7", "/api/index.php"))
        self.assertFalse(m("/v2/alpha/{code}", "/other/v2/alpha/UKR", "/restcountries/rest"))      # unknown prefix kept
        self.assertFalse(m("/v2/alpha/{code}", "/restcountries/rest/v3.1/alpha/UKR", "/restcountries/rest"))  # versions differ
        self.assertTrue(m("/v1.40/containers/json", "/v4.0.0/containers/json", "/v4.0.0"))   # request version is the base

    def test_outcomes(self):
        bp = "/rest"
        self.assertEqual(review.attribute(candidate(), ENDPOINTS, bp)[0], "Attributed")
        self.assertEqual(review.attribute(candidate(url="http://h/rest/v2/region/europe"), ENDPOINTS, bp)[0],
                         "Not attributed")
        self.assertEqual(review.attribute(candidate(method="GET", url="http://h/rest/v2/items"), ENDPOINTS, bp)[0],
                         "Not attributed")                                     # README names POST
        self.assertEqual(review.attribute(candidate(defect="rc#2"), ENDPOINTS, bp)[0], "Inconclusive")
        no_req = candidate()
        no_req["buggyExchange"][0].pop("request")
        self.assertEqual(review.attribute(no_req, ENDPOINTS, bp)[0], "Inconclusive")

    def test_unknown_defect_is_an_error(self):
        with self.assertRaises(SystemExit):
            review.attribute(candidate(defect="rc#99"), ENDPOINTS, "/rest")

    def test_version_dependent_fields_are_inconclusive(self):
        c = candidate()
        c["test"]["steps"][0]["assertions"][0]["path"] = "$.info.Version"
        self.assertEqual(review.attribute(c, ENDPOINTS, "/rest"),
                         ("Inconclusive", "failing check at the endpoint targets only non-diagnostic fields"))
        h = candidate()
        h["test"]["steps"][0]["assertions"][0] = {"type": "header", "name": "Libpod-API-Version", "op": "equals",
                                                  "value": "4.0.0"}
        self.assertEqual(review.attribute(h, ENDPOINTS, "/rest")[0], "Inconclusive")
        self.assertTrue(review.diagnostic({"type": "body", "path": "$.versions[0].name"}))   # 'name' is diagnostic
        self.assertTrue(review.diagnostic({"type": "status", "op": "equals", "value": 200}))

    def test_one_diagnostic_failure_is_enough(self):
        c = candidate()
        c["test"]["steps"][0]["assertions"].insert(0, {"type": "body", "path": "$.gitCommit", "op": "equals",
                                                       "value": "x"})
        c["failingAssertions"] = [dict(c["failingAssertions"][0], index=0), dict(c["failingAssertions"][0], index=1)]
        self.assertEqual(review.attribute(c, ENDPOINTS, "/rest")[0], "Attributed")


class Inventory(unittest.TestCase):
    def test_inventory_checks(self):
        eps = {"nocodb#1": {}, "nocodb#2": {}}
        review.check_inventory(eps, 2, review.inventory_sha256(["nocodb#2", "nocodb#1"]))
        with self.assertRaises(SystemExit):
            review.check_inventory(eps, 3)
        with self.assertRaises(SystemExit):
            review.check_inventory(eps, 2, review.inventory_sha256(["nocodb#1", "nocodb#3"]))


class Grouping(unittest.TestCase):
    def groups(self, recs):
        return review.build_groups(recs, {r["candidateId"]: "Attributed" for r in recs})

    def test_identical_candidates_merge(self):
        g = self.groups([candidate("K-1"), candidate("K-2")])
        self.assertEqual(len(g), 1)
        self.assertEqual(sorted(next(iter(g.values()))["members"]), ["K-1", "K-2"])

    def test_material_differences_split(self):
        base = candidate("K-1")
        variants = {
            "method": candidate("K-2", method="POST"),
            "query": candidate("K-3", url="http://h/rest/v2/alpha/UKR?fields=capital"),
            "path": candidate("K-4", url="http://h/rest/v2/alpha/UA"),
            "body": candidate("K-5", req_body='{"a":1}'),
            "patched value": candidate("K-6", patched='{"capital":"Kyiv "}'),
            "buggy value": candidate("K-7", buggy='{"capital":"Kiew"}'),
            "assertion": candidate("K-8", query_value="KYIV"),
        }
        for name, v in variants.items():
            with self.subTest(name):
                self.assertEqual(len(self.groups([base, v])), 2)

    def test_auth_and_earlier_steps_split(self):
        a = candidate("K-1")
        b = copy.deepcopy(a)
        b["candidateId"] = "K-2"
        b["buggyExchange"][0]["request"]["auth"] = "none"
        self.assertEqual(len(self.groups([a, b])), 2)
        c = copy.deepcopy(a)
        c["candidateId"] = "K-3"
        c["failingAssertions"][0]["step"] = 2
        c["test"]["steps"].insert(0, {"method": "POST", "path": "/v2/items", "assertions": []})
        c["buggyExchange"] = [step(1, "POST", "http://h/rest/v2/items", 201, "{}", (), '{"n":"x"}'),
                              dict(a["buggyExchange"][0], step=2)]
        c["patchedExchange"] = [step(1, "POST", "http://h/rest/v2/items", 201, "{}", (), '{"n":"x"}'),
                                dict(a["patchedExchange"][0], step=2)]
        d = copy.deepcopy(c)
        d["candidateId"] = "K-4"
        d["buggyExchange"][0]["request"]["body"] = '{"n":"y"}'           # setup step differs
        self.assertEqual(len(self.groups([c, d])), 2)

    def test_json_key_order_does_not_split(self):
        self.assertEqual(len(self.groups([candidate("K-1", req_body='{"a":1,"b":2}'),
                                          candidate("K-2", req_body='{"b": 2, "a": 1}')])), 1)

    def test_missing_attribution_is_an_error(self):
        with self.assertRaises(SystemExit):
            review.build_groups([candidate("K-1"), candidate("K-2")], {"K-1": "Attributed"})

    def test_headers_in_identity(self):
        a, b, c = candidate("K-1"), candidate("K-2"), candidate("K-3")
        a["buggyExchange"][0]["request"]["headers"] = {"Accept": "application/json", "Authorization": "Bearer 1"}
        b["buggyExchange"][0]["request"]["headers"] = {"accept": "application/json", "Authorization": "Bearer 2"}
        c["buggyExchange"][0]["request"]["headers"] = {"Accept": "text/plain"}
        self.assertEqual(len(self.groups([a, b])), 1)     # name case and volatile Authorization ignored
        self.assertEqual(len(self.groups([a, c])), 2)     # a different relevant header splits

    def test_mixed_attribution_is_an_error(self):
        recs = [candidate("K-1"), candidate("K-2")]
        with self.assertRaises(SystemExit):
            review.build_groups(recs, {"K-1": "Attributed", "K-2": "Not attributed"})

    def test_sheet_is_blind(self):
        rec = candidate("K-1")
        rec.update({"arm": "C", "seed": 3, "strategy": "C1", "callId": "x|C|3|GET /a"})  # must never leak
        g = self.groups([rec])
        with tempfile.TemporaryDirectory() as d:
            ep = os.path.join(d, "ep.json")
            bl = os.path.join(d, "b.jsonl")
            at = os.path.join(d, "a.jsonl")
            write(ep, json.dumps(ENDPOINTS))
            write(bl, json.dumps(rec) + "\n")
            write(at, json.dumps({"candidateId": "K-1", "attribution": "Attributed"}) + "\n")
            review.main(["group", "--blinded", bl, "--attribution", at, "--endpoints", ep, "--out", d])
            with open(os.path.join(d, "review_sheet.csv"), encoding="utf-8") as f:
                sheet = f.read()
            for word in ("K-1", "strategy", "seed", "callId", "C1"):
                self.assertNotIn(word, sheet)
            self.assertIn(next(iter(g)), sheet)


class Selection(unittest.TestCase):
    EP = {"endpoints": [{"method": "POST", "path": "/v4.0.0/libpod/containers/create"},
                        {"method": None, "path": "/libpod/containers/{name}/json"}]}

    def call(self, tests, arm="A", valid=True):
        return {"callId": f"podman|{arm}|1|op", "arm": arm, "validation": {"schemaValid": valid},
                "response": json.dumps({"tests": tests})}

    def test_any_step_selects_whole_suite(self):
        # POST create (matches) then GET another endpoint: the suite is selected because of the POST step,
        # even if a later failure would show up elsewhere
        tests = [{"title": "t", "steps": [{"method": "GET", "path": "/libpod/info", "assertions": []}]},
                 {"title": "u", "steps": [{"method": "POST", "path": "/libpod/containers/create", "assertions": []},
                                          {"method": "GET", "path": "/libpod/containers/{name}/top", "assertions": []}]}]
        ok, reason = review.select_suite(self.call(tests), self.EP, "/v4.0.0")
        self.assertTrue(ok)
        self.assertIn("test 1 step 1 POST", reason)

    def test_no_matching_step_excluded(self):
        tests = [{"title": "t", "steps": [{"method": "GET", "path": "/libpod/images/json", "assertions": []},
                                          {"method": "POST", "path": "/libpod/containers/{name}/start", "assertions": []}]}]
        self.assertEqual(review.select_suite(self.call(tests), self.EP, "/v4.0.0"),
                         (False, "no step matches a triggering endpoint"))

    def test_method_and_templates(self):
        get_create = [{"title": "t", "steps": [{"method": "GET", "path": "/libpod/containers/create", "assertions": []}]}]
        self.assertFalse(review.select_suite(self.call(get_create), self.EP, "/v4.0.0")[0])      # README names POST
        var_seg = [{"title": "t", "steps": [{"method": "GET", "path": "/libpod/containers/${cid}/json", "assertions": []}]}]
        self.assertTrue(review.select_suite(self.call(var_seg), self.EP, "/v4.0.0")[0])
        tmpl_vs_literal = {"endpoints": [{"method": None, "path": "/libpod/containers/json"}]}
        step_tmpl = [{"title": "t", "steps": [{"method": "GET", "path": "/libpod/containers/{name}", "assertions": []}]}]
        self.assertTrue(review.select_suite(self.call(step_tmpl), tmpl_vs_literal, "/v4.0.0")[0])  # could send it

    def test_unresolvable_path_keeps_suite(self):
        tests = [{"title": "t", "steps": [{"method": "GET", "path": "${location}", "assertions": []}]}]
        ok, reason = review.select_suite(self.call(tests), self.EP, "/v4.0.0")
        self.assertTrue(ok)
        self.assertIn("not statically resolvable", reason)

    def test_invalid_suites_and_arm_blindness(self):
        tests = [{"title": "t", "steps": [{"method": "POST", "path": "/libpod/containers/create", "assertions": []}]}]
        self.assertEqual(review.select_suite(self.call(tests, valid=False), self.EP, "/v4.0.0")[0], False)
        results = {review.select_suite(self.call(tests, arm=a), self.EP, "/v4.0.0") for a in "ABC"}
        self.assertEqual(len(results), 1)                                        # identical for every arm

    def test_cli_logs_every_suite(self):
        with tempfile.TemporaryDirectory() as d:
            calls = os.path.join(d, "calls.jsonl")
            yes = [{"title": "t", "steps": [{"method": "POST", "path": "/libpod/containers/create", "assertions": []}]}]
            no = [{"title": "t", "steps": [{"method": "GET", "path": "/libpod/info", "assertions": []}]}]
            c1, c2 = self.call(yes), self.call(no)
            c2["callId"] = "podman|B|1|other"
            write(calls, json.dumps(c1) + "\n" + json.dumps(c2) + "\n")
            ep = os.path.join(d, "ep.json")
            write(ep, json.dumps({"podman#1": self.EP}))
            review.main(["select", "--calls", calls, "--endpoints", ep, "--base-path", "/v4.0.0", "--out", d])
            with open(os.path.join(d, "selection-log.jsonl"), encoding="utf-8") as f:
                log = [json.loads(x) for x in f]
            self.assertEqual([(x["callId"], x["selected"]) for x in log], [("podman|A|1|op", True), ("podman|B|1|other", False)])
            with open(os.path.join(d, "plan-select-podman_1.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "podman|A|1|op\n")


class Verdicts(unittest.TestCase):
    def test_expand(self):
        groups = [{"groupId": "G-a", "defect": "d", "attribution": "Attributed", "members": ["K-1", "K-2"]},
                  {"groupId": "G-b", "defect": "d", "attribution": "Attributed", "members": ["K-3"]},
                  {"groupId": "G-c", "defect": "d", "attribution": "Not attributed", "members": ["K-4"]}]
        c1 = {"G-a": "Confirmed", "G-b": "Confirmed", "G-c": "Spurious"}
        c2 = {"G-a": "Confirmed", "G-b": "Related", "G-c": "Inconclusive"}
        rows, k, dis = review.expand(groups, c1, c2)
        both = {r["candidateId"]: r["confirmedByBoth"] for r in rows}
        self.assertEqual(both, {"K-1": True, "K-2": True, "K-3": False, "K-4": False})
        self.assertTrue(next(r for r in rows if r["candidateId"] == "K-3")["confirmedOrRelatedByBoth"])
        self.assertEqual(dis, 2)
        self.assertIsNotNone(k)

    def test_missing_verdict_stops(self):
        with self.assertRaises(SystemExit):
            review.expand([{"groupId": "G-a", "defect": "d", "attribution": "A", "members": ["K"]}],
                          {"G-a": "Confirmed"}, {})

    def test_csv_reader(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "v.csv")
            write(p, "```csv\nGroupId,Verdict,Rationale\nG-a,confirmed,x\n```\n", "utf-8-sig")
            self.assertEqual(review._verdicts(p), {"G-a": "Confirmed"})


if __name__ == "__main__":
    unittest.main()
