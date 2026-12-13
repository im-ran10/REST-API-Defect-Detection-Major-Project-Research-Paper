"""Base-URL normalisation (protocol 6.4: base URL -> http://api.local) for all three targets. Synthetic records only;
the base URLs are read from the target configuration files in scripts/, never from run records.
Run: python3 -m unittest -v test_base_urls   (from followup/analysis)"""
import json, os, re, unittest
import evidence as ev
from test_evidence import CTX, step, test

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding='utf-8') as fh:
        return fh.read()


def configured_bases():
    """{project: baseUrl} as the runner was configured. nocodb has no example target file: nocodb_setup.py writes its
    target with this default."""
    nocodb = re.search(r'BASE = os\.environ\.get\("NOCODB_URL", "([^"]+)"\)', read('scripts', 'nocodb', 'nocodb_setup.py'))
    return {'dolibarr': json.loads(read('scripts', 'targets', 'dolibarr.example.json'))['baseUrl'],
            'podman': json.loads(read('scripts', 'targets', 'podman.example.json'))['baseUrl'],
            'nocodb': nocodb.group(1)}


def item_with(url_prefix, path='/things/1'):
    """A failing episode whose every free-text field carries url_prefix + path."""
    u = url_prefix + path
    t = test(steps=[step(1, 404, None, body=f'{{"self":"{u}"}}', url=u, hdr={'location': u})])
    s = t['run']['steps'][0]
    s['request']['headers'] = {'referer': u}
    s['request']['body'] = {'callback': u}
    s['assertions'][0]['detail'] = f'see {u}'
    s['extracted'] = {'href': u}
    t['reason'] = f'request to {u} failed'
    return ev.build_item(CTX, t)


class ConfiguredBases(unittest.TestCase):
    def test_each_configured_base_url_becomes_the_neutral_base_in_every_field(self):
        for project, base in configured_bases().items():
            with self.subTest(project=project):
                item = item_with(base)
                s = item['steps'][0]
                want = 'http://api.local/things/1'
                self.assertEqual(s['request']['url'], want)
                self.assertEqual(s['request']['headers']['referer'], want)
                self.assertEqual(s['response']['headers']['location'], want)
                self.assertEqual(s['response']['body'], f'{{"self":"{want}"}}')
                self.assertEqual(s['extracted'], {'href': want})
                self.assertIn(want, s['request']['body'])
                self.assertEqual(s['assertions'][0]['detail'], f'see {want}')
                self.assertEqual(item['reason'], f'request to {want} failed')

    def test_server_root_without_the_base_path_is_also_neutral(self):
        for project, base in configured_bases().items():
            with self.subTest(project=project):
                root = re.match(r'https?://[^/]+', base).group(0)
                item = item_with(root, '/_ping')
                self.assertEqual(item['steps'][0]['request']['url'], 'http://api.local/_ping')

    def test_heldout_sheet_and_method_input_show_no_local_host(self):
        for project in ('podman', 'nocodb'):
            with self.subTest(project=project):
                t = test(steps=[step(1, url=configured_bases()[project] + '/things/1',
                                     hdr={'location': configured_bases()[project] + '/things/9'})])
                sheet = ev.render_sheet('S1', ev.method_item(CTX, t, ['Invalid input is rejected']))
                self.assertNotIn('local host', {h[0] for h in ev.leak_scan(sheet)})
                self.assertIn('location: http://api.local/things/9', sheet)


if __name__ == '__main__':
    unittest.main()
