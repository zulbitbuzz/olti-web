"""The PC apps through the website: the real OLTI web_relay.py (from the admin's OLTI folder) talks to this website and
to a fake local app server, as a PC would. Checks roles, refused actions, the page rewrite and that tokens never leak."""
import json, shutil, sys, tempfile, threading, time, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oltiweb import auth as A, olti as O
import server as S

OLTI = Path(json.loads((ROOT / ('config.json' if (ROOT / 'config.json').is_file() else 'config.contoh.json')).read_text(encoding='utf-8'))['olti_folder_admin'])
sys.path.insert(0, str(OLTI))
try: import web_relay
except ImportError: web_relay = None

TOKEN = 'T0KEN-of-this-pc-123456789'

class FakeApp(BaseHTTPRequestHandler):
    pages = 0
    """Like app_server.py: the page carries the token; API calls need it."""
    def log_message(self, *a): pass
    def send(self, code, data, ctype='application/json; charset=utf-8'):
        data = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == '/ping': return self.send(200, {'ok': True})
        if u.path == '/': FakeApp.pages += 1; return self.send(200, f'<!doctype html><html><head><title>x</title></head><body><script>const TOKEN=\'{TOKEN}\';</script><img src="/api/gambar?t=WEB&path=a"></body></html>'.encode(), 'text/html; charset=utf-8')
        if u.path == '/api/gambar': return self.send(200 if q.get('t') == TOKEN else 403, b'\x89PNG-image', 'image/png')
        if self.headers.get('X-OLTI-Token') != TOKEN: return self.send(403, {'error': 'Tidak diizinkan'})
        if u.path == '/api/status': return self.send(200, {'ok': True, 'dari': 'pc', 'q': q})
        if u.path == '/api/besar': return self.send(200, {'ok': True, 'isi': 'naskah ' * 20000})
        if u.path == '/api/video':   # like app_server.send_video: parts of a file
            data = bytes(range(256)) * 40; a, _, b = (self.headers.get('Range') or 'bytes=0-').split('=')[1].partition('-')
            a = int(a); b = min(int(b) if b else len(data) - 1, a + 4095)
            self.send_response(206); self.send_header('Content-Type', 'video/mp4'); self.send_header('Content-Range', f'bytes {a}-{b}/{len(data)}')
            self.send_header('Accept-Ranges', 'bytes'); self.send_header('Content-Length', str(b - a + 1)); self.end_headers(); self.wfile.write(data[a:b + 1]); return
        if u.path == '/api/lama':
            time.sleep(1.5); return self.send(200, {'ok': True, 'lama': True})
        return self.send(404, {'error': 'Tidak ada'})
    def do_POST(self):
        if self.headers.get('X-OLTI-Token') != TOKEN: return self.send(403, {'error': 'Tidak diizinkan'})
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        return self.send(200, {'ok': True, 'diterima': body, 'jalur': self.path})

@unittest.skipIf(web_relay is None, 'OLTI admin folder (web_relay.py) not found')
class PcAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); S.LOGS = Path(cls.d) / 'logs'
        cls.auth = A.Auth(cls.d)
        for u in ('admin', 'ava', 'boss', 'gista'): cls.auth.accept(cls.auth.invite(u), 'password ' + u, 'id_' + u)
        cls.olti = O.Olti('http://x', master='m' * 64, opener=lambda b, t: {'ok': True})
        app = cls.app = S.App({'nama_situs': 'T', 'alamat_publik': '', 'https_saja': False}, auth=cls.auth, olti=cls.olti)
        cls.web = ThreadingHTTPServer(('127.0.0.1', 0), S.make_handler(app)); cls.port = cls.web.server_address[1]
        cls.pcapp = ThreadingHTTPServer(('127.0.0.1', 0), FakeApp)
        for s in (cls.web, cls.pcapp): threading.Thread(target=s.serve_forever, daemon=True).start()
        cls.stop = threading.Event()
        cls.pc = web_relay.Relay(f'http://127.0.0.1:{cls.port}', 'EDITOR_1', cls.olti.key('EDITOR_1'), 'v4.0',
                                 app=f'http://127.0.0.1:{cls.pcapp.server_address[1]}', token=TOKEN, start_app=lambda: None)
        threading.Thread(target=cls.pc.run, args=(cls.stop.is_set,), daemon=True).start()
        for _ in range(50):
            if app.relay.online('EDITOR_1'): break
            time.sleep(0.1)
    @classmethod
    def tearDownClass(cls): cls.stop.set(); cls.web.shutdown(); cls.pcapp.shutdown(); shutil.rmtree(cls.d, ignore_errors=True)

    def req(self, path, body=None, cookie='', headers=None, raw=False):
        h = {'X-OLTI': '1'} if body is not None else {}
        h.update(headers or {})
        if cookie: h['Cookie'] = cookie
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}{path}', data=json.dumps(body).encode() if body is not None else None, headers=h, method='POST' if body is not None else 'GET')
        try:
            with urllib.request.urlopen(r, timeout=30) as x: data, code, hd = x.read(), x.status, x.headers
        except urllib.error.HTTPError as e: data, code, hd = e.read(), e.code, e.headers
        return code, (data if raw or 'json' not in (hd.get('Content-Type') or '') else json.loads(data or b'{}')), hd
    def login(self, u):
        code, _, h = self.req('/api/masuk', {'id': 'id_' + u, 'password': 'password ' + u}); self.assertEqual(code, 200)
        return h.get('Set-Cookie').split(';')[0]

    def test_pc_app_through_the_website(self):
        S.OWN = set()   # the test browser counts as another computer (the same-PC case is tested below)
        ava, gista, boss, admin = (self.login(u) for u in ('ava', 'gista', 'boss', 'admin'))
        self.assertEqual(self.req('/pc/EDITOR_1/api/status')[0], 401)                       # not signed in
        code, page, h = self.req('/pc/EDITOR_1/', cookie=ava, raw=True); self.assertEqual(code, 200)
        self.assertNotIn(TOKEN.encode(), page)                                               # this PC's token never reaches a browser
        self.assertIn(b'/static/pc_shim.js" data-pc="EDITOR_1"', page); self.assertIn(b'"/pc/EDITOR_1/api/gambar', page)
        self.assertIn("'unsafe-inline'", h['Content-Security-Policy']); self.assertEqual(h['X-Frame-Options'], 'SAMEORIGIN')
        code, d, _ = self.req('/pc/EDITOR_1/api/status?x=1', cookie=ava); self.assertEqual((code, d['dari'], d['q']), (200, 'pc', {'x': '1'}))
        code, img, _ = self.req('/pc/EDITOR_1/api/gambar?t=WEB&path=a', cookie=ava, raw=True); self.assertEqual((code, img), (200, b'\x89PNG-image'))
        self.assertEqual(self.req('/pc/EDITOR_1/api/lama', cookie=ava)[1]['lama'], True)    # a slow answer still comes back
        code, part, h = self.req('/pc/EDITOR_1/api/video?path=x.mp4', cookie=ava, headers={'Range': 'bytes=5000-'}, raw=True)
        self.assertEqual((code, h['Content-Range'], len(part), part[:2]), (206, 'bytes 5000-9095/10240', 4096, bytes([5000 % 256, 5001 % 256])))   # a video in parts
        self.assertEqual(self.req('/pc/EDITOR_1/api/status', cookie=gista)[0], 403)        # another editor's PC
        code, d, _ = self.req('/pc/EDITOR_1/api/antrean', {'op': 'add', 'kind': 'SCRIPT'}, cookie=ava)
        self.assertEqual((code, d['diterima']['kind']), (200, 'SCRIPT'))                   # the editor works on their own PC
        self.assertEqual(self.req('/pc/EDITOR_1/api/antrean', {'op': 'add'}, cookie=ava, headers={'X-OLTI': ''})[0], 403)   # no CSRF
        self.assertEqual(self.req('/pc/EDITOR_1/api/status', cookie=boss)[0], 200)         # boss looks
        self.assertEqual(self.req('/pc/EDITOR_1/api/antrean', {'op': 'add'}, cookie=boss)[0], 403)   # ... but changes nothing
        self.assertEqual(self.req('/pc/EDITOR_1/api/antrean', {'op': 'add'}, cookie=admin)[0], 200)
        for path, body in (('/api/open', {}), ('/api/agent', {'op': 'stop'}), ('/api/update', {'op': 'pasang'}), ('/api/akun', {'op': 'login'})):
            self.assertEqual(self.req('/pc/EDITOR_1' + path, body, cookie=admin)[0], 403, path)   # only in front of that PC
        code, d, _ = self.req('/pc/EDITOR_3/api/status', cookie=admin); self.assertEqual(code, 503); self.assertIn('belum tersambung', d['error'])
        code, page, _ = self.req('/pc/EDITOR_3/', cookie=admin, raw=True); self.assertEqual(code, 503); self.assertIn(b'pc_offline.js', page)
        code, d, _ = self.req('/api/pc', cookie=ava); self.assertEqual([p['id'] for p in d['pc']], ['EDITOR_1'])
        self.assertTrue(d['pc'][0]['tersambung']); self.assertEqual(d['pc'][0]['versi'], 'v4.0')
        code, d, _ = self.req('/api/pc', cookie=boss); self.assertEqual(len(d['pc']), 6); self.assertFalse(any(p['boleh_ubah'] for p in d['pc']))
        self.assertEqual(self.req('/pc/EDITOR_9/', cookie=admin)[0], 404)

    def test_buttons_work_when_the_browser_is_on_that_pc(self):
        # 2026-10-13 (Ava, on her own PC: 'Buka folder proyek' was refused): the browser on that PC itself may open things there
        ava = self.login('ava')
        for _ in range(50):
            if self.app.relay.ips.get('EDITOR_1') is not None: break
            time.sleep(0.1)
        old = S.OWN
        try:
            S.OWN = set(self.app.relay.ips['EDITOR_1']) or {'192.0.2.7'}
            if not self.app.relay.ips['EDITOR_1']: self.app.relay.ips['EDITOR_1'] = {'192.0.2.7'}
            code, d, _ = self.req('/pc/EDITOR_1/api/open', {'path': 'C:/x'}, cookie=ava); self.assertEqual((code, d['jalur']), (200, '/api/open'))
            self.assertIn(b'data-lokal="1"', self.req('/pc/EDITOR_1/', cookie=ava, raw=True)[1])
            self.assertEqual(self.req('/pc/EDITOR_1/api/agent', {'op': 'stop'}, cookie=ava)[0], 403)   # never: stopping the agent
            S.OWN = {'198.51.100.9'}                                                                       # another computer
            self.assertEqual(self.req('/pc/EDITOR_1/api/open', {'path': 'C:/x'}, cookie=ava)[0], 403)
            self.assertIn(b'data-lokal="0"', self.req('/pc/EDITOR_1/', cookie=ava, raw=True)[1])
        finally: S.OWN = old
        self.assertTrue(self.app.relay.on_pc('EDITOR_1', '192.0.2.50') is False)
        self.app.relay.ips['EDITOR_2'] = {'192.0.2.50'}; self.assertTrue(self.app.relay.on_pc('EDITOR_2', '192.0.2.50'))

    def test_faster_through_the_website(self):
        # 2026-10-13 (the user: the website sometimes felt slower than the app): big answers packed by the PC and gzipped to
        # the browser, an editor PC's app page kept per version, result stills kept by the browser
        import gzip
        ava = self.login('ava')
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}/pc/EDITOR_1/api/besar', headers={'Cookie': ava, 'Accept-Encoding': 'gzip'})
        with urllib.request.urlopen(r, timeout=30) as x:
            self.assertEqual(x.headers['Content-Encoding'], 'gzip'); raw = x.read()
        self.assertLess(len(raw), 20000); self.assertEqual(json.loads(gzip.decompress(raw))['isi'], 'naskah ' * 20000)
        self.assertEqual(self.req('/pc/EDITOR_1/api/besar', cookie=ava)[1]['isi'][:7], 'naskah ')     # without gzip: plain
        n = FakeApp.pages; self.req('/pc/EDITOR_1/', cookie=ava, raw=True); self.req('/pc/EDITOR_1/', cookie=ava, raw=True)
        self.assertLessEqual(FakeApp.pages - n, 1)                                                      # asked from the PC at most once
        code, _, h = self.req('/pc/EDITOR_1/api/gambar?t=WEB&path=a', cookie=ava, raw=True)
        self.assertEqual((code, h['Cache-Control']), (200, 'private, max-age=86400'))
        self.assertEqual(web_relay.WORKERS, 16)

    def test_only_real_pcs_connect(self):
        bad = urllib.request.Request(f'http://127.0.0.1:{self.port}/pc-relay/ambil', data=b'{}', method='POST',
                                     headers={'X-OLTI': '1', 'X-OLTI-Editor': 'EDITOR_2', 'X-OLTI-Key': self.olti.key('EDITOR_1')})
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(bad, timeout=10)
        self.assertEqual(e.exception.code, 403)
        # a PC cannot answer a request meant for another PC
        self.assertFalse(S.relay_mod.Relay(self.olti.key, ['EDITOR_1', 'EDITOR_2']).answer('EDITOR_2', 'x', 200, 'a', ''))

    def test_relay_rules_on_the_pc(self):
        self.assertTrue(web_relay.refused('POST', '/api/capcut', {}))
        self.assertIsNone(web_relay.refused('POST', '/api/capcut', {}, lokal=True))        # the browser is on this PC
        self.assertTrue(web_relay.refused('POST', '/api/agent', {}, lokal=True))           # never from the website
        self.assertTrue(web_relay.refused('POST', '/api/update', {'op': 'kembali'}))
        self.assertIsNone(web_relay.refused('POST', '/api/update', {'op': 'terbit'}))
        self.assertIsNone(web_relay.refused('GET', '/api/hasil', None))
        self.assertTrue(web_relay.refused('GET', '/../local_config.json', None))
        self.assertEqual(web_relay.address({'bridge_url': 'http://ZUL-KANTOR:47910/olti'}, {}).lower(), 'http://zul-kantor:8080')
        self.assertIsNone(web_relay.address({'bridge_url': 'https://script.google.com/macros/s/x/exec'}, {}))
        self.assertIsNone(web_relay.address({'bridge_url': 'http://ZUL-KANTOR:47910/olti'}, {'alamat_web': ''}))
        self.assertEqual(web_relay.address({}, {'alamat_web': 'https://olti.example.com/'}), 'https://olti.example.com')

if __name__ == '__main__': unittest.main()
