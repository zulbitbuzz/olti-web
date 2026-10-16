"""Tests of the OLTI website (python -m unittest discover tests). No real OLTI server is needed: a fake answers."""
import json, shutil, subprocess, sys, tempfile, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oltiweb import auth as A, olti as O, api as P, dub as D
import server as S

class FakeOlti:
    """Answers like lan_server for the list actions; records who asked."""
    def __init__(self): self.calls = []
    def __call__(self, body, timeout):
        self.calls.append(body); w = body.get('what'); e = body['editor']
        if body['action'] != 'list': return {'ok': True}
        if w == 'dasbor':
            if e != 'MANAGER': return {'ok': False, 'error': 'Dasbor hanya untuk MANAGER'}
            return {'ok': True, 'panels': [{'editor': 'EDITOR_1', 'status': 'SELESAI', 'versi': 'v3.19', 'terlihat': 1, 'disk': {'bebas_gb': 25}}],
                    'rows': [['J1', 'VIDEO', 'SELESAI', '2026-10-12T02:00:00Z', '2026-10-12T02:10:00Z', 1, 'COMPLETED | versi v3.19 | Hasil: C:\\BITBUZZ\\2026-10-12 Senin\\E1-12okt2026-01 X-2020\\HASIL\\FINAL_OLTI.mp4', 'EDITOR_1'],
                             ['J2', 'SCRIPT', 'GAGAL', '2026-10-12T03:00:00Z', '', 0, 'x', 'EDITOR_2']]}
        if w == 'riwayat': return {'ok': True, 'rows': [['J9', 'VIDEO', 'SELESAI', '2026-10-12T02:00:00Z', '', 1, 'msg', e]]}
        if w in ('naskah', 'naskah_semua'):
            row = [''] * 22; row[1] = 'VID00000001'; row[5] = '하나'; row[14] = 'C:\\x'; row[15] = 'EDITOR_1'; row[4] = 'SUMBER RAHASIA'
            return {'ok': True, 'rows': [row]}
        if w == 'kandidat': return {'ok': True, 'rows': [[False, 'J', 90, 1000, 'ch', 'judul', 'https://y', '', 'Film', '2020', '', '', '', '', 'SIAP', 'VID00000001']]}
        return {'ok': True}

class AuthTests(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); self.clock = [1000.0]; self.a = A.Auth(self.d, clock=lambda: self.clock[0])
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)
    def test_invitation_password_login_and_limits(self):
        self.assertFalse(self.a.check_password('ava', 'x' * 12))                       # no password until invited
        tok = self.a.invite('ava'); self.assertEqual(self.a.invitation(tok), 'ava')
        with self.assertRaises(ValueError): self.a.accept(tok, 'abcd', 'ava')         # password under 5
        with self.assertRaises(ValueError): self.a.accept(tok, 'abc12', 'av')         # ID under 3
        with self.assertRaises(ValueError): self.a.accept(tok, 'abc12', 'ava zul')    # no spaces in an ID
        self.a.accept(tok, 'kata sandi panjang', 'Ava.Editor1')                         # own ID, own password
        self.assertIsNone(self.a.slot_of('ava'))                                       # the old name is not an ID
        with self.assertRaises(ValueError): self.a.accept(self.a.invite('gista'), 'abc12', 'ava.editor1')   # ID taken (any case)
        self.assertEqual(self.a.accept(self.a.invite('gista'), 'g1$t4', 'gis'), 'gista')                    # 3-letter ID, 5-character password
        self.assertIsNone(self.a.invitation(tok))                                      # one use
        raw = Path(self.d, 'pengguna.json').read_text(encoding='utf-8'); self.assertNotIn('kata sandi panjang', raw)   # only the hash
        s = self.a.login('ava.EDITOR1', 'kata sandi panjang', '1.2.3.4'); self.assertEqual(self.a.session(s)['editor'], 'EDITOR_1')
        self.assertNotIn(s, Path(self.d, 'sesi.json').read_text(encoding='utf-8'))      # session token only hashed
        for _ in range(A.FAILS_MAX):
            with self.assertRaises(ValueError): self.a.login('ava.editor1', 'salah', '5.6.7.8')
        with self.assertRaises(ValueError) as e: self.a.login('ava.editor1', 'kata sandi panjang', '9.9.9.9')
        self.assertIn('Terlalu banyak', str(e.exception))                              # paused after too many wrong tries
        self.clock[0] += A.FAILS_WINDOW + 1; self.assertTrue(self.a.login('ava.editor1', 'kata sandi panjang', '9.9.9.9'))
        self.clock[0] += A.IDLE_S + 1; self.assertIsNone(self.a.session(s))            # idle session ends
        old = self.a.invite('jati'); self.clock[0] += A.INVITE_S + 1
        with self.assertRaises(ValueError): self.a.accept(old, 'x' * 12)               # expired invitation

class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); cls.fake = FakeOlti(); S.LOGS = Path(cls.d) / 'logs'   # never the real log
        cls.auth = A.Auth(cls.d)
        for u in ('admin', 'ava', 'boss'): cls.auth.accept(cls.auth.invite(u), 'password ' + u + ' panjang', 'id_' + u)
        app = S.App({'nama_situs': 'T', 'alamat_publik': '', 'https_saja': False}, auth=cls.auth, olti=O.Olti('http://x', master='m' * 64, opener=cls.fake))
        app.seri = D.Seri(Path(cls.d) / 'dub_seri')                                       # never the real data/
        app.dub_status_dir = Path(cls.d) / 'dub_status'
        cls.app = app
        cls.srv = ThreadingHTTPServer(('127.0.0.1', 0), S.make_handler(app)); cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); shutil.rmtree(cls.d, ignore_errors=True)
    def req(self, path, body=None, cookie='', headers=None):
        h = {'X-OLTI': '1'} if body is not None else {}
        h.update(headers or {});
        if cookie: h['Cookie'] = cookie
        if body is not None: h['Content-Type'] = 'application/json'
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}{path}', data=json.dumps(body).encode() if body is not None else None, headers=h, method='POST' if body is not None else 'GET')
        try:
            with urllib.request.urlopen(r) as x: return x.status, json.loads(x.read() or b'{}') if 'json' in x.headers.get('Content-Type', '') else x.read(), x.headers
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}'), e.headers
    def login(self, u):
        code, _, h = self.req('/api/masuk', {'id': 'ID_' + u, 'password': 'password ' + u + ' panjang'}); self.assertEqual(code, 200)
        c = h.get('Set-Cookie'); self.assertIn('HttpOnly', c); self.assertIn('SameSite=Strict', c); return c.split(';')[0]
    def test_roles_and_data(self):
        self.assertEqual(self.req('/api/dasbor')[0], 401)                                  # not signed in
        ava, admin, boss = self.login('ava'), self.login('admin'), self.login('boss')
        self.assertEqual(self.req('/api/dasbor', cookie=ava)[0], 403)                       # editors: no Dasbor
        code, d, _ = self.req('/api/dasbor', cookie=admin); self.assertEqual(code, 200)
        self.assertEqual(d['rows'][1]['kode'], 'E1-12okt2026-01 X-2020'); self.assertEqual(d['panels'][0]['label'], 'Editor[1]Ava')
        self.assertEqual(self.req('/api/dasbor', cookie=boss)[0], 200)
        self.fake.calls.clear(); self.req('/api/riwayat', cookie=ava)
        self.assertEqual(self.fake.calls[-1]['editor'], 'EDITOR_1')                         # an editor asks with their own key
        self.assertNotIn('versi', self.fake.calls[-1])                                     # never looks like an editor PC online
        code, n, _ = self.req('/api/naskah', cookie=ava); self.assertEqual(n['rows'][0]['sumber'], '')   # source text never sent
        self.assertEqual(self.req('/api/pengguna', cookie=ava)[0], 403); self.assertEqual(self.req('/api/pengguna', cookie=admin)[0], 200)
        code, u, _ = self.req('/api/undang', {'user': 'jati'}, cookie=admin); self.assertIn('/undangan/', u['tautan'])
        self.assertEqual(self.req('/api/undang', {'user': 'jati'}, cookie=ava)[0], 403)
    def test_security(self):
        admin = self.login('admin')
        self.assertEqual(self.req('/api/undang', {'user': 'jati'}, cookie=admin, headers={'X-OLTI': ''})[0], 403)                        # no header: refused
        self.assertEqual(self.req('/api/undang', {'user': 'jati'}, cookie=admin, headers={'Origin': 'http://jahat.example'})[0], 403)    # other site
        code, body, h = self.req('/static/../oltiweb/auth.py'); self.assertNotEqual(code, 200)
        code, body, h = self.req('/'); self.assertEqual(code, 200)
        self.assertIn("script-src 'self'", h['Content-Security-Policy']); self.assertEqual(h['X-Frame-Options'], 'DENY')
        self.assertEqual(self.req('/api/masuk', {'id': 'id_admin', 'password': 'salah'})[0], 401)
        self.assertEqual(self.req('/api/masuk', {'id': 'admin', 'password': 'password admin panjang'})[0], 401)   # the slot name is not the ID
    def test_dubbing_panel(self):
        self.assertEqual(self.req('/api/dub/EDITOR_1/status')[0], 401)                      # not signed in
        ava = self.login('ava')
        code, d, _ = self.req('/api/dub/pc', cookie=ava); self.assertEqual(code, 200); self.assertEqual(len(d['pc']), 6)
        code, d, _ = self.req('/api/dub/EDITOR_2/status', cookie=ava); self.assertEqual(code, 503); self.assertIn('Panel Dubbing', d['error'])
        self.assertEqual(self.req('/dub-relay/ambil', {'tunggu': 0}, headers={'X-OLTI-Editor': 'EDITOR_2', 'X-OLTI-Key': 'salah'})[0], 403)
        key = self.app.olti.key('EDITOR_2'); pc = {'X-OLTI-Editor': 'EDITOR_2', 'X-OLTI-Key': key}
        self.assertEqual(self.req('/dub-relay/ambil', {'tunggu': 0}, headers=pc)[0], 200)   # the PC is now connected
        def panel():   # the PC takes the request and answers it (any person may use any PC for Dubbing)
            import base64
            for _ in range(50):
                got = self.req('/dub-relay/ambil', {'tunggu': 1}, headers=pc)[1]['permintaan']
                if got:
                    r = got[0]; self.assertEqual(r['path'], '/status')
                    self.req('/dub-relay/jawab', {'id': r['id'], 'status': 200, 'ctype': 'application/json',
                                                  'body': base64.b64encode(b'{"ok": true, "items": []}').decode()}, headers=pc); return
        t = threading.Thread(target=panel); t.start()
        code, d, _ = self.req('/api/dub/EDITOR_2/status', cookie=ava); t.join()
        self.assertEqual(code, 200); self.assertEqual(d['items'], [])
        self.assertEqual(self.req('/api/dub/EDITOR_2/../status', cookie=ava)[0], 404)        # only plain action names
        self.assertEqual(self.req('/api/dub/EDITOR_2/aksi', {'op': 'gpu'}, cookie=ava)[0], 403)   # GPU install: admins only
        import time as _t; t0 = _t.time()                                                   # 2026-10-15: next look comes from the
        code, d, _ = self.req('/api/dub/EDITOR_2/status', cookie=ava)                       # website's copy at once, no PC answer needed
        self.assertEqual((code, d['items']), (200, [])); self.assertIn('umur', d); self.assertLess(_t.time() - t0, 2)
    def test_dubbing_series_refusals_publish_news(self):   # web v1.1
        ava = self.login('ava')
        e2 = {'X-OLTI-Editor': 'EDITOR_2', 'X-OLTI-Key': self.app.olti.key('EDITOR_2')}
        e4 = {'X-OLTI-Editor': 'EDITOR_4', 'X-OLTI-Key': self.app.olti.key('EDITOR_4')}
        # shared series: the first PC adds, a second PC can only ADD (a different voice is a conflict, the stored one stays)
        s1 = {'title': 'Seri A', 'names': {'王': '왕'}, 'cast': {'주인공': {'voice': 'Doyoon'}}}
        code, d, _ = self.req('/dub-relay/seri-kirim', {'nama': 'Seri A', 'series': s1, 'prompt': '```p```'}, headers=e2)
        self.assertEqual((code, d['versi'], d['konflik']), (200, 1, []))
        s2 = {'title': 'lain', 'names': {'王': '임금', '李': '이'}, 'cast': {'주인공': {'voice': 'Wonwoo'}, '소녀': {'voice': 'Mongsil'}}}
        code, d, _ = self.req('/dub-relay/seri-kirim', {'nama': 'Seri A', 'series': s2, 'prompt': 'lain'}, headers=e4)
        self.assertEqual(d['versi'], 2); self.assertEqual(len(d['konflik']), 1)
        g = self.req('/dub-relay/seri-ambil', {'nama': 'Seri A'}, headers=e4)[1]
        self.assertEqual(g['series']['names'], {'王': '왕', '李': '이'}); self.assertEqual(g['series']['cast']['주인공']['voice'], 'Doyoon')
        self.assertEqual(g['series']['title'], 'Seri A'); self.assertEqual(g['prompt'], '```p```')
        self.assertEqual(self.req('/dub-relay/ambil', {'tunggu': 0}, headers=e4)[1]['seri'], {'Seri A': 2})
        self.assertEqual(self.req('/dub-relay/seri-kirim', {'nama': '../x', 'series': s1}, headers=e2)[1]['konflik'], [])   # name made safe
        self.assertFalse((Path(self.d) / 'x').exists())
        code, d, _ = self.req('/api/dub/seri', cookie=ava); self.assertEqual(code, 200)
        a = next(x for x in d['seri'] if x['seri'] == 'Seri A'); self.assertEqual((a['versi'], a['prompt'], len(a['konflik'])), (2, True, 1))
        self.req('/dub-relay/seri-kirim', {'nama': 'Seri A', 'series': {'cast': {'주인공': {'voice': 'Doyoon', 'act_fixed': True}}}}, headers=e2)
        self.assertTrue(self.req('/dub-relay/seri-ambil', {'nama': 'Seri A'}, headers=e4)[1]['series']['cast']['주인공']['act_fixed'])   # new field on a known role is added
        # a refused panel is remembered with the reason and shown on Kesiapan PC
        self.assertEqual(self.req('/dub-relay/ambil', {'tunggu': 0}, headers={'X-OLTI-Editor': 'EDITOR_5', 'X-OLTI-Key': 'salah'})[1]['error'],
                         'Ditolak website: kunci OLTI di PC itu tidak cocok')
        self.req('/dub-relay/ambil', {'tunggu': 0}, headers={'X-OLTI-Editor': 'PC_ASING', 'X-OLTI-Key': 'x'})
        d = self.req('/api/dub/pc', cookie=ava)[1]
        self.assertEqual(next(p for p in d['pc'] if p['id'] == 'EDITOR_5')['ditolak']['alasan'], 'kunci OLTI di PC itu tidak cocok')
        self.assertIn('PC_ASING', d['ditolak_lain']); self.assertFalse(d['telegram'])
        # auto-publish: only the admin PC, only a newer version
        import base64, io, zipfile
        S.DUB_PAKET = Path(self.d) / 'dub_paket_auto'
        def pk(v):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as z: z.writestr('bitbuzz-cn-dubbing/VERSION', v); z.writestr('bitbuzz-cn-dubbing/scripts/cd_panel.py', '#')
            return base64.b64encode(buf.getvalue()).decode()
        self.assertEqual(self.req('/dub-relay/terbit', {'versi': 'dub-1.3', 'paket': pk('dub-1.3')}, headers=e2)[0], 403)
        mg = {'X-OLTI-Editor': 'MANAGER', 'X-OLTI-Key': self.app.olti.key('MANAGER')}
        code, d, _ = self.req('/dub-relay/terbit', {'versi': 'dub-1.3', 'paket': pk('dub-1.3'), 'catatan': 'baru'}, headers=mg)
        self.assertEqual((code, d['terbaru']['versi'], d['terbaru']['oleh']), (200, 'dub-1.3', 'otomatis'))
        self.assertEqual(self.req('/dub-relay/terbit', {'versi': 'dub-1.2', 'paket': pk('dub-1.2')}, headers=mg)[0], 409)
        self.assertEqual(self.req('/dub-relay/terbit', {'versi': 'dub-1.10', 'paket': pk('dub-1.10')}, headers=mg)[1]['terbaru']['versi'], 'dub-1.10')
        # news: no paired Telegram chat → nothing sent, still ok
        self.assertEqual(self.req('/dub-relay/kabar', {'status': 'selesai', 'tag': 't'}, headers=e2)[1], {'ok': True, 'telegram': False})
    def test_dubbing_skill_update(self):
        import base64, io, zipfile
        S.DUB_PAKET = Path(self.d) / 'dub_paket'                                            # never the real data/
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('bitbuzz-cn-dubbing/VERSION', 'dub-1.1\n'); z.writestr('bitbuzz-cn-dubbing/scripts/cd_panel.py', '# panel')
        paket = buf.getvalue()
        ava, admin = self.login('ava'), self.login('admin')
        self.assertEqual(self.req('/api/dub-terbit', {'pc': 'EDITOR_3'}, cookie=ava)[0], 403)   # admins only
        pc = {'X-OLTI-Editor': 'EDITOR_3', 'X-OLTI-Key': self.app.olti.key('EDITOR_3')}
        self.assertIsNone(self.req('/dub-relay/ambil', {'tunggu': 0}, headers=pc)[1]['skill'])  # nothing published yet
        def panel():   # that PC packs its own skill folder when asked
            for _ in range(50):
                got = self.req('/dub-relay/ambil', {'tunggu': 1, 'versi': 'dub-1.1'}, headers=pc)[1]['permintaan']
                if got:
                    self.assertEqual(got[0]['path'], '/paket')
                    self.req('/dub-relay/jawab', {'id': got[0]['id'], 'status': 200, 'ctype': 'application/zip', 'body': base64.b64encode(paket).decode()}, headers=pc); return
        t = threading.Thread(target=panel); t.start()
        code, d, _ = self.req('/api/dub-terbit', {'pc': 'EDITOR_3', 'catatan': 'uji'}, cookie=admin); t.join()
        self.assertEqual(code, 200, d); self.assertEqual(d['terbaru']['versi'], 'dub-1.1')
        self.assertEqual(self.req('/dub-relay/ambil', {'tunggu': 0}, headers=pc)[1]['skill']['versi'], 'dub-1.1')
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}/dub-relay/paket', data=b'{}', headers=dict(pc, **{'X-OLTI': '1'}), method='POST')
        with urllib.request.urlopen(r) as x: self.assertEqual(x.read(), paket)                 # the package itself, same bytes
        self.assertEqual(self.req('/dub-relay/paket', {}, headers={'X-OLTI-Editor': 'EDITOR_3', 'X-OLTI-Key': 'salah'})[0], 403)
        code, d, _ = self.req('/api/dub/pc', cookie=ava); self.assertEqual(d['terbaru']['versi'], 'dub-1.1'); self.assertFalse(d['admin'])
    def test_page_scripts_are_valid(self):
        node = shutil.which('node')
        if not node: self.skipTest('node tidak ada')
        for f in ('app.js', 'i18n.js'):
            r = subprocess.run([node, '--check', str(ROOT / 'web' / f)], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)
        html = (ROOT / 'web' / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn('onclick=', html); self.assertNotRegex(html, r'<script>(?!</)')                                         # CSP: no inline scripts

if __name__ == '__main__':
    unittest.main()
