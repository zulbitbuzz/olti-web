"""Bitbuzz OLTI website server (2026-10-12). Python standard library only.

  python server.py            start the website (config.json: host, port, OLTI server address)

Pages are static files in web/; data comes from /api/* after login. Security: sessions in an HttpOnly SameSite=Strict
cookie, every POST needs the X-OLTI header (a cross-site page cannot send it) and a matching Origin, strict security
headers, request bodies limited to 1 MB, tokens never written to the log.
"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import json, mimetypes, sys, time, traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oltiweb import config, auth as auth_mod, olti as olti_mod, api as api_mod

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'
LOGS = ROOT / 'logs'
COOKIE = 'olti_sesi'
MAX_BODY = 1024 * 1024

def log(line):
    LOGS.mkdir(exist_ok=True)
    with (LOGS / 'web.log').open('a', encoding='utf-8') as f: f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + line + '\n')

class App:
    def __init__(self, cfg, auth=None, olti=None):
        self.cfg = cfg
        self.auth = auth or auth_mod.Auth()
        self.olti = olti or olti_mod.Olti(cfg['olti_server'], cfg['olti_folder_admin'])
        self.api = api_mod.Api(self.olti)

def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = 'OLTIWeb'; sys_version = ''
        def log_message(self, fmt, *a): pass   # own log without tokens

        # ----- helpers -----
        def headers_common(self, kind):
            self.send_header('X-Content-Type-Options', 'nosniff'); self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'same-origin')
            self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if app.cfg.get('https_saja'): self.send_header('Strict-Transport-Security', 'max-age=31536000')
            if kind == 'api': self.send_header('Cache-Control', 'no-store')

        def send_json(self, code, value, cookie=None):
            data = json.dumps(value, ensure_ascii=False).encode('utf-8')
            self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(data)))
            if cookie is not None: self.send_header('Set-Cookie', cookie)
            self.headers_common('api'); self.end_headers(); self.wfile.write(data)

        def send_file(self, path):
            data = path.read_bytes(); kind = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
            if kind.startswith('text/') or kind in ('application/javascript',): kind += '; charset=utf-8'
            self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-cache'); self.headers_common('file'); self.end_headers(); self.wfile.write(data)

        def cookie_token(self):
            for part in (self.headers.get('Cookie') or '').split(';'):
                k, _, v = part.strip().partition('=')
                if k == COOKIE: return v
            return ''

        def cookie_value(self, token, max_age):
            secure = '; Secure' if app.cfg.get('https_saja') else ''
            return f'{COOKIE}={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={max_age}{secure}'

        def person(self): return app.auth.session(self.cookie_token())
        def address(self): return self.client_address[0]
        def safe_path(self): return re_token.sub('/undangan/…', urlparse(self.path).path)

        def body(self):
            n = int(self.headers.get('Content-Length') or 0)
            if n > MAX_BODY: raise ValueError('Data terlalu besar.')
            raw = self.rfile.read(n) if n else b'{}'
            try: v = json.loads(raw.decode('utf-8') or '{}')
            except ValueError: raise ValueError('Data tidak valid.') from None
            if not isinstance(v, dict): raise ValueError('Data tidak valid.')
            return v

        def same_origin(self):
            origin = self.headers.get('Origin')
            if origin and urlparse(origin).netloc != self.headers.get('Host'): return False
            return self.headers.get('X-OLTI') == '1'

        # ----- GET -----
        def do_GET(self):
            u = urlparse(self.path); path = u.path; q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if path == '/' or path.startswith('/undangan/'): return self.send_file(WEB / 'index.html')
                if path.startswith('/static/'):
                    f = (WEB / path[len('/static/'):]).resolve()
                    if WEB.resolve() in f.parents and f.is_file(): return self.send_file(f)
                    return self.send_json(404, {'ok': False, 'error': 'Tidak ada'})
                if path == '/api/undangan':
                    user = app.auth.invitation(q.get('t', ''))
                    return self.send_json(200, {'ok': bool(user), 'nama': app.auth.users[user]['nama'] if user else '',
                                                'saran_id': (app.auth.users[user].get('login_id') or user) if user else '',
                                                'min_id': auth_mod.MIN_ID, 'min_password': app.auth.min_password})
                p = self.person()
                if path == '/api/saya': return self.send_json(200, {'ok': True, 'masuk': bool(p), 'saya': app.api.me(p) if p else None, 'situs': app.cfg['nama_situs']})
                if not p: return self.send_json(401, {'ok': False, 'error': 'Silakan masuk dulu.'})
                if path == '/api/dasbor': return self.send_json(200, dict(app.api.dashboard(p), ok=True))
                if path == '/api/riwayat': return self.send_json(200, dict(app.api.history(p, q.get('editor')), ok=True))
                if path == '/api/naskah': return self.send_json(200, dict(app.api.scripts(p), ok=True))
                if path == '/api/kandidat': return self.send_json(200, dict(app.api.candidates(p), ok=True))
                if path == '/api/pengguna':
                    if p['peran'] != 'admin': raise PermissionError('Hanya admin.')
                    return self.send_json(200, {'ok': True, 'pengguna': app.auth.overview()})
                return self.send_json(404, {'ok': False, 'error': 'Tidak ada'})
            except PermissionError as e: return self.send_json(403, {'ok': False, 'error': str(e)})
            except olti_mod.OltiError as e: return self.send_json(502, {'ok': False, 'error': str(e)})
            except Exception as e:
                log(f'ERROR GET {self.safe_path()}: {type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}')
                return self.send_json(500, {'ok': False, 'error': 'Kesalahan di server website.'})

        # ----- POST -----
        def do_POST(self):
            path = urlparse(self.path).path
            if not self.same_origin(): return self.send_json(403, {'ok': False, 'error': 'Permintaan ditolak.'})
            try:
                b = self.body()
                if path == '/api/masuk':
                    try: token = app.auth.login(b.get('id') or b.get('user'), b.get('password'), self.address())
                    except ValueError as e: log(f'login gagal {str(b.get("id") or b.get("user"))[:30]} dari {self.address()}'); return self.send_json(401, {'ok': False, 'error': str(e)})
                    log(f'login {str(b.get("id") or b.get("user"))[:30]} dari {self.address()}')
                    return self.send_json(200, {'ok': True}, cookie=self.cookie_value(token, auth_mod.MAX_S))
                if path == '/api/undangan':
                    user = app.auth.accept(b.get('t', ''), str(b.get('password') or ''), str(b.get('id') or ''))
                    log(f'password diatur: {user}')
                    return self.send_json(200, {'ok': True, 'user': user})
                p = self.person()
                if path == '/api/keluar':
                    app.auth.logout(self.cookie_token()); return self.send_json(200, {'ok': True}, cookie=self.cookie_value('', 0))
                if not p: return self.send_json(401, {'ok': False, 'error': 'Silakan masuk dulu.'})
                if path == '/api/undang':
                    if p['peran'] != 'admin': raise PermissionError('Hanya admin.')
                    token = app.auth.invite(str(b.get('user') or ''))
                    base = app.cfg.get('alamat_publik') or f"http://{self.headers.get('Host')}"
                    log(f'undangan dibuat untuk {b.get("user")} oleh {p["user"]}')
                    return self.send_json(200, {'ok': True, 'tautan': f'{base}/undangan/{token}', 'berlaku_hari': auth_mod.INVITE_S // 86400})
                return self.send_json(404, {'ok': False, 'error': 'Tidak ada'})
            except PermissionError as e: return self.send_json(403, {'ok': False, 'error': str(e)})
            except ValueError as e: return self.send_json(400, {'ok': False, 'error': str(e)})
            except olti_mod.OltiError as e: return self.send_json(502, {'ok': False, 'error': str(e)})
            except Exception as e:
                log(f'ERROR POST {path}: {type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}')
                return self.send_json(500, {'ok': False, 'error': 'Kesalahan di server website.'})
    return Handler

import re
re_token = re.compile(r'/undangan/[^/]+')

def main():
    cfg = config.load()
    app = App(cfg)
    srv = ThreadingHTTPServer((cfg['host'], int(cfg['port'])), make_handler(app))
    log(f'website dinyalakan di {cfg["host"]}:{cfg["port"]}')
    print(f'Website OLTI berjalan di port {cfg["port"]} ({cfg.get("alamat_publik") or "lokal"})', flush=True)
    srv.serve_forever()

if __name__ == '__main__':
    main()
