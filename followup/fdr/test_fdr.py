"""Unit tests for the FDR-rules baseline (protocol 5): vendored analyzer pinned, adapters, r2b graph adapter, and the
per-rule table agreeing with the unchanged analyzer. Synthetic inputs only.
Run: python3 -m unittest -v test_fdr   (from followup/fdr)"""
import hashlib, json, os, unittest
import fdr_rules as fr
from rule_table import table_category, table_text
from error_analyzer import ErrorAnalyzer

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR_SHA = '9dfb68de06f3f4d3533b3238483e89917286987c81069340090232d741f41aca'
OPS = [('GET', '/orders'), ('POST', '/orders'), ('GET', '/orders/{id}'), ('GET', '/orders/new'), ('PUT', '/orders/{id}'),
       ('GET', '/orders/{id}/lines'), ('GET', '/orders/{ref}/lines')]


def analyze(status, body, params=None, graph=None):
    raw = body if isinstance(body, str) else json.dumps(body)
    resp = fr.response_input({'response': {'status': status, 'body': raw}})
    req = {'path_params': params or {}}
    return ErrorAnalyzer().analyze(resp, req, graph)['index'], table_category(resp, req, graph)


class Vendor(unittest.TestCase):
    def test_analyzer_is_byte_identical_to_the_archive(self):
        with open(os.path.join(HERE, 'vendor', 'error_analyzer.py'), 'rb') as fh:
            self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), VENDOR_SHA)

    def test_licence_kept(self):
        with open(os.path.join(HERE, 'vendor', 'LICENSE'), encoding='utf-8') as fh:
            self.assertIn('MIT License', fh.read())


class Routes(unittest.TestCase):
    def test_literal_beats_template(self):
        self.assertEqual(fr.route_match('GET', 'http://h/api/orders/new', OPS, '/api')[0], ('GET', '/orders/new'))
        op, params, amb = fr.route_match('GET', 'http://h/api/orders/7?x=1', OPS, '/api')
        self.assertEqual((op, params, amb), (('GET', '/orders/{id}'), {'id': '7'}, False))

    def test_trailing_slash_method_and_unmatched(self):
        self.assertEqual(fr.route_match('PUT', 'http://h/orders/7/', OPS)[0], ('PUT', '/orders/{id}'))
        self.assertEqual(fr.route_match('DELETE', 'http://h/orders/7', OPS), (None, {}, False))
        self.assertEqual(fr.route_match('GET', 'http://h/orders/7/x', OPS), (None, {}, False))

    def test_ambiguity_flagged(self):
        op, params, amb = fr.route_match('GET', 'http://h/orders/7/lines', OPS)
        self.assertTrue(amb); self.assertEqual(op, ('GET', '/orders/{id}/lines'))

    def test_empty_segment_never_matches_a_parameter(self):
        self.assertEqual(fr.route_match('GET', 'http://h/orders//lines', OPS)[0], None)


class Adapters(unittest.TestCase):
    def test_response_body_forms(self):
        self.assertEqual(table_text(fr.response_input({'response': {'status': 404, 'body': '{"error":{"code":404,"message":"Not found"}}'}})), '')
        self.assertEqual(table_text(fr.response_input({'response': {'status': 400, 'body': '{"message":"bad","code":3}'}})), 'bad 3')
        self.assertEqual(table_text(fr.response_input({'response': {'status': 500, 'body': '[1,2]'}})), '[1,2]')
        self.assertEqual(table_text(fr.response_input({'response': {'status': 400, 'body': 'plain text'}})), 'plain text')
        self.assertEqual(table_text(fr.response_input({'response': {'status': 400, 'body': ''}})), '')

    def test_failing_step_is_the_last_step(self):
        t = {'run': {'steps': [{'step': 1, 'request': {'method': 'POST', 'url': 'http://h/orders'}, 'response': {'status': 200, 'body': '3'}},
                               {'step': 2, 'request': {'method': 'GET', 'url': 'http://h/orders/3'}, 'response': {'status': 404, 'body': ''}}]}}
        resp, req, graph, info = fr.analyzer_inputs(t, OPS)
        self.assertEqual((resp['status_code'], req['path_params'], info['operation']), (404, {'id': '3'}, ('GET', '/orders/{id}')))
        self.assertIsNone(graph)


class Rules(unittest.TestCase):
    """One positive fixture per rule and the order effects; the analyzer and the table must agree on each."""
    CASES = [
        ('r0 5xx', 503, 'not found', None, 7),
        ('r1 401 beats keywords', 401, 'not found', None, 5),
        ('r1 403', 403, '', {'id': '1'}, 5),
        ('r2a keyword beats 409', 409, {'message': 'Referenced entity does not exist'}, None, 1),
        ('r2a 404 with Not Found body, no params', 404, 'Not Found', None, 1),
        ('r3 409', 409, 'conflict', None, 4),
        ('r3 stale keyword on 400', 400, 'version conflict', None, 4),
        ('r4 malformed keyword', 400, {'error': 'JSON parse error at 1'}, None, 2),
        ('r5 422', 422, '', None, 3),
        ('r5 constraint keyword', 400, {'error': 'limit must be positive'}, None, 3),
        ('r5 405 "not allowed" is a constraint keyword', 405, 'Method Not Allowed', None, 3),
        ('r5 constraint name regex', 400, 'violation of maxLength', None, 3),
        ('r6 404 empty body, no params', 404, '', None, 6),
        ('r6 405 empty body', 405, '', None, 6),
        ('r7 bare 400 with text', 400, 'Bad request', None, 2),
        ('r7 bare 400 empty', 400, '', None, 7),
        ('r8 404 with params, no keyword', 404, '', {'id': '9'}, 1),
        ('r9 2xx anchor', 200, {'id': 3}, None, 7),
        ('r9 429', 429, 'slow down', None, 7),
        ('r9 other 4xx', 418, 'teapot', None, 7),
        ('array body uses raw text', 404, [{'msg': 'no such thing'}], {'id': '9'}, 1),
    ]

    def test_each_rule(self):
        for name, status, body, params, want in self.CASES:
            with self.subTest(name):
                self.assertEqual(analyze(status, body, params), (want, want))


class R2b(unittest.TestCase):
    SPEC = {'swagger': '2.0', 'basePath': '/api', 'definitions': {'Order': {'type': 'object', 'properties': {
                'id': {'type': 'integer'}, 'customer': {'$ref': '#/definitions/Customer'}}},
            'Customer': {'type': 'object', 'properties': {'id': {'type': 'integer'}, 'name': {'type': 'string'}}}},
            'paths': {'/orders': {'get': {'responses': {'200': {'schema': {'type': 'array', 'items': {'$ref': '#/definitions/Order'}}}}},
                                  'post': {'responses': {'200': {'schema': {'type': 'integer'}}}}},
                      '/orders/{id}': {'get': {'responses': {'200': {'schema': {'$ref': '#/definitions/Order'}}}}},
                      '/customers/{customer_id}': {'get': {'responses': {'200': {'description': 'no schema'}}}}}}

    def test_field_paths_like_their_traversal(self):
        f = fr.response_fields(self.SPEC)
        self.assertEqual(f[('GET', '/orders')], {'[0].id', '[0].customer.id', '[0].customer.name'})
        self.assertEqual(f[('POST', '/orders')], set())
        self.assertEqual(f[('GET', '/orders/{id}')], {'id', 'customer.id', 'customer.name'})

    def test_name_similarity_verbatim_examples(self):
        self.assertEqual(fr._name_similarity('id', '[0].id'), 1.0)
        self.assertEqual(fr._name_similarity('id', 'customer.id'), 0.5)
        self.assertEqual(fr._name_similarity('customer_id', 'customer.id'), 1.0)
        self.assertEqual(fr._name_similarity('id', '[0]'), 0.0)

    def test_self_and_consumers_excluded_and_exercise_counts(self):
        f = fr.response_fields(self.SPEC)
        g = fr.StaticProducerGraph(f, [])
        self.assertEqual(g.producers_of('id'), [('GET', '/orders')])                 # GET /orders/{id} needs id itself
        self.assertEqual(g.producers_of('customer_id'), [('GET', '/orders'), ('GET', '/orders/{id}')])
        self.assertTrue(fr.StaticProducerGraph(f, [('GET', '/orders')]).was_exercised(('GET', '/orders')))

    def test_r2b_fires_only_when_no_producer_ran_earlier(self):
        ops = fr.spec_operations(self.SPEC); f = fr.response_fields(self.SPEC)
        step = lambda m, u, st, b='': {'request': {'method': m, 'url': 'http://h/api' + u}, 'response': {'status': st, 'body': b}}
        alone = {'run': {'steps': [step('GET', '/customers/5', 400, 'oops')]}}
        after = {'run': {'steps': [step('GET', '/orders', 200, '[]'), step('GET', '/customers/5', 400, 'oops')]}}
        a = fr.fdr_diagnose(alone, ops, '/api', f); b = fr.fdr_diagnose(after, ops, '/api', f)
        self.assertEqual((a['index'], a['producer_edge_unsatisfied']), (1, True))     # r2b -> 1
        self.assertEqual((b['index'], b['producer_edge_unsatisfied']), (2, False))    # r7 bare 400 with text
        self.assertEqual(fr.fdr_diagnose(alone, ops, '/api', None)['index'], 2)     # C rules only
        for t in (alone, after):
            resp, req, graph, _ = fr.analyzer_inputs(t, ops, '/api', f)
            self.assertEqual(ErrorAnalyzer().analyze(resp, req, graph)['index'], table_category(resp, req, graph))

    def test_mapping(self):
        self.assertEqual(fr.FDR_TO_LABEL, {1: 'R1', 2: 'R3a', 3: 'R3b', 4: 'R2', 5: 'R4', 6: 'R5', 7: 'FDR7'})


if __name__ == '__main__':
    unittest.main()
