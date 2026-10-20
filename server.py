"""Bitbuzz OLTI website server (2026-10-12). Python standard library only.

  python server.py            start the website (config.json: host, port, OLTI server address)

Pages are static files in web/; data comes from /api/* after login. Security: sessions in an HttpOnly SameSite=Strict
cookie, every POST needs the X-OLTI header (a cross-site page cannot send it) and a matching Origin, strict security
headers, request bodies limited to 1 MB, tokens never written to the log.
"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import gzip, json, mimetypes, re, socket, sys, threading, time, traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oltiweb import config, auth as auth_mod, olti as olti_mod, api as api_mod, relay as relay_mod, dub as dub_mod

ROOT = Path(__file__).resolve().parent
VERSI = 'web v1.1'   # website version at the bottom of the menu (web v1.0 2026-10-12; v1.1 2026-10-14: shared series, auto-publish, Telegram, refusals)
DUB_PAKET = ROOT / 'data' / 'dub_paket'   # published Dubbing skill packages (data/ is never in Git)
WEB = ROOT / 'web'
LOGS = ROOT / 'logs'
COOKIE = 'olti_sesi'
MAX_BODY = 1024 * 1024
MAX_ANSWER = 25 * 1024 * 1024   # a PC's answer (pages, still images)
MAX_PART = 9 * 1024 * 1024      # one 8 MB part of a file uploaded to a PC (/api/unggah-bagian, /api/unggah-bahan)
PART_PATHS = ('/api/unggah-bagian', '/api/unggah-bahan')
# 2026-10-13 (Ava used the website on her own PC; 'Buka folder proyek' was refused): when the browser runs on that PC
# itself, what opens on its screen works like in the app window. Never from another computer.
AT_THIS_PC = {'/api/open', '/api/putar', '/api/capcut', '/api/typecast', '/api/hubungkan', '/api/shortcut'}

def own_addresses():
    """This website computer's IPv4 addresses (a browser on it connects as 127.0.0.1)."""
    import socket
    try: return {i for i in socket.gethostbyname_ex(socket.gethostname())[2] if not i.startswith('127.')}
    except OSError: return set()
OWN = own_addresses()
PC_RE = re.compile(r'^/pc/(MANAGER|EDITOR_[1-5])(/.*)?$')
DUB_RE = re.compile(r'^/api/dub/(MANAGER|EDITOR_[1-5])(/[a-z]+)$')
DUB_OFFLINE = 'Panel Dubbing di PC ini belum tersambung (PC mati, atau MULAI_PANEL_DUBBING belum dinyalakan).'
# actions that only make sense in front of that PC (the PC refuses them too: web_relay.refused)
LOCAL_ONLY = {'/api/open', '/api/putar', '/api/capcut', '/api/typecast', '/api/hubungkan', '/api/shortcut', '/api/pertama', '/api/unggah', '/api/agent'}

def log(line):
    LOGS.mkdir(exist_ok=True)
    with (LOGS / 'web.log').open('a', encoding='utf-8') as f: f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + line + '\n')

class App:
    def __init__(self, cfg, auth=None, olti=None):
        self.cfg = cfg
        self.auth = auth or auth_mod.Auth()
        self.olti = olti or olti_mod.Olti(cfg['olti_server'], cfg['olti_folder_admin'])
        self.api = api_mod.Api(self.olti)
        self.relay = relay_mod.Relay(self.olti.key, list(api_mod.EDITOR_LABEL))
        self.pages = {}   # (editor, OLTI version) -> that PC's app page (it only changes with the version)
        # Dubbing CN→KO (2026-10-12): each PC's Dubbing panel (skill bitbuzz-cn-dubbing, cd_panel.py) asks on its own channel
        # with the same editor key; kept apart from the OLTI app relay so the two never mix.
        self.dub = relay_mod.Relay(self.olti.key, list(api_mod.EDITOR_LABEL))
        self.seri = dub_mod.Seri(ROOT / 'data' / 'dub_seri')            # one series book for every PC (2026-10-14)
        self.tg = dub_mod.Telegram(cfg.get('olti_folder_admin'), log)    # the OLTI bot, for finished / failed dubbings
        self.dub_tolak = {}   # refused Dubbing panels: id -> {waktu, ip, alasan} (shown on Kesiapan PC)
        # 2026-10-15 (the user: Antrean stayed empty > 5 s while Gista's PC was busy): the last /status of every connected
        # panel, refreshed in the background, so the Antrean page answers at once and never waits for a busy PC
        self.dub_status, self.dub_sibuk, self.dub_lock = {}, set(), threading.Lock()
        self.dub_status_dir = ROOT / 'data' / 'dub_status'

    def dub_segarkan(self, editor):
        """Ask that PC's panel for /status in the background (at most one at a time per PC)."""
        with self.dub_lock:
            if editor in self.dub_sibuk: return
            self.dub_sibuk.add(editor)
        def go():
            t = time.time()
            try:
                a = self.dub.request(editor, 'GET', '/status', '', b'', timeout=120)
                if a['status'] == 200: self.dub_simpan_status(editor, a['body'])
                if time.time() - t > 10: log(f'dub {editor} /status lambat dijawab PC: {time.time() - t:.0f} dtk')
            except relay_mod.Offline: pass
            except Exception as e: log(f'dub {editor} /status galat: {type(e).__name__}: {e}')
            finally:
                with self.dub_lock: self.dub_sibuk.discard(editor)
        threading.Thread(target=go, daemon=True).start()

    def dub_simpan_status(self, editor, body):
        """Keep the last /status of that PC in memory and on this computer (data/dub_status/<PC>.json, never in Git):
        lets the admin (and Claude on this PC) see an editor PC's queue, estimates and step speeds without its files."""
        self.dub_status[editor] = {'waktu': time.time(), 'body': body}
        try:
            d = self.dub_status_dir; d.mkdir(parents=True, exist_ok=True)
            (d / f'{editor}.json').write_bytes(body)
        except OSError: pass

    def dub_pantau(self):
        """Every 10 s: refresh /status of every connected Dubbing panel."""
        while True:
            for e in list(self.dub.editors):
                if self.dub.online(e): self.dub_segarkan(e)
            time.sleep(10)

def dub_kunci_deepseek():
    try: return (Path.home() / '.deepseek' / 'api_key.txt').read_text(encoding='utf-8-sig').strip() or None
    except OSError: return None

def dub_terbaru():
    """The newest published Dubbing skill (versi, sha256, ukuran, catatan, waktu, dari) or None."""
    try: return json.loads((DUB_PAKET / 'terbaru.json').read_text(encoding='utf-8'))
    except (OSError, ValueError): return None

def versi_angka(v):
    try: return tuple(int(x) for x in str(v).split('-', 1)[1].split('.'))
    except (IndexError, ValueError): return ()

def dub_simpan(data, catatan, dari, who):
    """Store a skill package sent by a PC's panel: its VERSION file names the version. Keeps the last 3 packages."""
    import hashlib, io, zipfile
    try: z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile: raise ValueError('Paket dari PC rusak.')
    names = set(z.namelist())
    if 'bitbuzz-cn-dubbing/VERSION' not in names or 'bitbuzz-cn-dubbing/scripts/cd_panel.py' not in names: raise ValueError('Paket tidak lengkap (VERSION / cd_panel.py).')
    versi = z.read('bitbuzz-cn-dubbing/VERSION').decode('utf-8').strip()[:20]
    if not re.fullmatch(r'dub-\d+\.\d+(\.\d+)?', versi): raise ValueError(f'Versi tidak sah: {versi}')
    sha = hashlib.sha256(data).hexdigest(); old = dub_terbaru()
    if old and old.get('versi') == versi and old.get('sha256') != sha: raise ValueError(f'{versi} sudah diterbitkan dengan isi lain. Naikkan versi di berkas VERSION dulu.')
    DUB_PAKET.mkdir(parents=True, exist_ok=True)
    (DUB_PAKET / f'{versi}.zip').write_bytes(data)
    info = {'versi': versi, 'sha256': sha, 'ukuran': len(data), 'catatan': str(catatan or '')[:2000], 'waktu': time.strftime('%Y-%m-%d %H:%M'), 'dari': dari, 'oleh': who}
    config.save_json(DUB_PAKET / 'terbaru.json', info)
    for f in sorted(DUB_PAKET.glob('dub-*.zip'), key=lambda p: p.stat().st_mtime)[:-3]: f.unlink()
    return info

def pc_allowed(person, editor, method):
    """Admin: every PC. Boss: every PC, looking only (GET). Editor: only their own PC."""
    if person['peran'] == 'admin': return True
    if person['peran'] == 'boss': return method == 'GET'
    return person['editor'] == editor

def pc_refused(method, path, body, lokal=False):
    """lokal: the browser runs on that PC (then what opens on its own screen is allowed)."""
    if method == 'POST' and path in LOCAL_ONLY and not (lokal and path in AT_THIS_PC): return 'Ini hanya bisa dilakukan langsung di PC editor itu (buka website di PC itu sendiri).'
    try: op = json.loads(body.decode('utf-8') or '{}').get('op') if method == 'POST' and body else None
    except (ValueError, AttributeError): op = None
    if path == '/api/update' and op in ('pasang', 'kembali') and not lokal: return 'Update dipasang di PC itu sendiri (atau otomatis).'
    if path == '/api/akun' and op in ('login', 'keluar') and not lokal: return 'Login/keluar akun Claude hanya di PC itu sendiri.'
    if not (path.startswith('/api/') or path == '/'): return 'Alamat tidak dikenal.'
    return None

def pc_page(html, editor, lokal=False):
    """That PC's own app page, adjusted to run inside the website: its calls go to /pc/<editor>/api/... (pc_shim.js)."""
    s = html.decode('utf-8', 'replace')
    s = s.replace('<head>', f'<head><script src="/static/pc_shim.js" data-pc="{editor}" data-lokal="{1 if lokal else 0}"></script>', 1)
    s = s.replace('"/api/gambar', f'"/pc/{editor}/api/gambar')
    return s.encode('utf-8')

def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = 'OLTIWeb'; sys_version = ''
        def log_message(self, fmt, *a): pass   # own log without tokens

        # ----- helpers -----
        def headers_common(self, kind):
            self.send_header('X-Content-Type-Options', 'nosniff')
            if kind != 'pcfile': self.send_header('X-Frame-Options', 'SAMEORIGIN' if kind == 'pc' else 'DENY')
            self.send_header('Referrer-Policy', 'same-origin')
            if kind == 'pc':   # a PC's own app page (inline scripts of the app), shown only inside this website
                self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'")
            else:
                self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if app.cfg.get('https_saja'): self.send_header('Strict-Transport-Security', 'max-age=31536000')
            if kind in ('api', 'pc'): self.send_header('Cache-Control', 'no-store')
            if kind == 'pcfile': self.send_header('X-Frame-Options', 'SAMEORIGIN')

        def packed(self, data, ctype, code=200):
            """2026-10-13 (the website felt slower than the app): text answers over 1 KB go gzipped when the browser accepts it
            (Kandidat 554 KB -> about a tenth). Never video/images or partial answers."""
            if code != 206 and len(data) > 1024 and 'gzip' in (self.headers.get('Accept-Encoding') or '') and any(k in ctype for k in ('json', 'text', 'html', 'javascript', 'css')):
                return gzip.compress(data, 5), True
            return data, False

        def send_json(self, code, value, cookie=None):
            data, z = self.packed(json.dumps(value, ensure_ascii=False).encode('utf-8'), 'json')
            self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(data)))
            if z: self.send_header('Content-Encoding', 'gzip'); self.send_header('Vary', 'Accept-Encoding')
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

        def send_raw(self, code, ctype, data, kind='pc', extra=None, cache=None):
            data, z = self.packed(data, ctype, code)
            self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(data)))
            if z: self.send_header('Content-Encoding', 'gzip'); self.send_header('Vary', 'Accept-Encoding')
            for k, v in (extra or {}).items(): self.send_header(k, v)
            if cache: self.send_header('Cache-Control', cache)
            self.headers_common(kind if not cache else 'pcfile'); self.end_headers(); self.wfile.write(data)

        def raw_body(self, limit=MAX_BODY):
            n = int(self.headers.get('Content-Length') or 0)
            if n > limit: raise ValueError('Data terlalu besar.')
            return self.rfile.read(n) if n else b''

        def pc(self, method):
            """/pc/<editor>/ (that PC's app page) and /pc/<editor>/api/... (its app calls), through the relay."""
            u = urlparse(self.path); m = PC_RE.match(u.path); editor, rest = m.group(1), m.group(2) or '/'
            p = self.person()
            if not p: return self.send_json(401, {'ok': False, 'error': 'Silakan masuk dulu.'})
            if not pc_allowed(p, editor, method):
                return self.send_json(403, {'ok': False, 'error': 'Boss hanya bisa melihat.' if p['peran'] == 'boss' else 'Tidak boleh membuka PC ini.'})
            body = self.raw_body(MAX_PART if rest in PART_PATHS else MAX_BODY) if method == 'POST' else b''
            if rest == '/index.html': rest = '/'
            lokal = app.relay.on_pc(editor, self.address(), OWN)
            why = pc_refused(method, rest, body, lokal)
            if why: return self.send_json(403, {'ok': False, 'error': why})
            query = '&'.join(x for x in u.query.split('&') if x and not x.startswith('t=')) if rest == '/api/gambar' else u.query
            ver = app.relay.version.get(editor) or ''
            keep = rest == '/' and ver and not ver.endswith('admin')   # the admin copy changes without a new number: never kept
            if keep and app.relay.online(editor):   # an editor PC's app page changes only with its version: kept here
                page = app.pages.get((editor, ver))
                if page: return self.send_raw(200, 'text/html; charset=utf-8', pc_page(page, editor, lokal))
            try: a = app.relay.request(editor, method, rest, query, body, timeout=180, range_=self.headers.get('Range') if rest == '/api/video' else None, lokal=lokal)
            except relay_mod.Offline as e:
                if rest == '/': return self.send_raw(503, 'text/html; charset=utf-8', OFFLINE_PAGE.replace(b'__PESAN__', str(e).encode('utf-8')))
                return self.send_json(503, {'ok': False, 'error': str(e)})
            data, ctype = a['body'], a['ctype']
            if rest == '/' and a['status'] == 200:
                if keep: app.pages[(editor, ver)] = data
                data = pc_page(data, editor, lokal); ctype = 'text/html; charset=utf-8'
            if rest == '/api/gambar' and a['status'] == 200:   # a result still does not change: the browser keeps it a day
                return self.send_raw(200, ctype, data, cache='private, max-age=86400')
            if method == 'POST': log(f'pc {editor} {rest} oleh {p["user"]} -> {a["status"]}')
            return self.send_raw(a['status'], ctype, data, extra=a.get('headers'))

        def pc_relay(self, path):
            """The PCs' side: /pc-relay/ambil (ask for work) and /pc-relay/jawab (an answer). The key comes in a header."""
            editor = self.headers.get('X-OLTI-Editor') or ''
            if not app.relay.check_pc(editor, self.headers.get('X-OLTI-Key') or ''): return self.send_json(403, {'ok': False, 'error': 'PC tidak dikenal'})
            b = json.loads((self.raw_body(MAX_ANSWER) or b'{}').decode('utf-8'))
            if path == '/pc-relay/ambil': return self.send_json(200, {'ok': True, 'permintaan': app.relay.take(editor, b.get('versi'), b.get('tunggu') or 25, b.get('ip'))})
            if path == '/pc-relay/jawab': return self.send_json(200, {'ok': app.relay.answer(editor, b.get('id'), b.get('status'), b.get('ctype'), b.get('body'), b.get('headers'), b.get('z'))})
            return self.send_json(404, {'ok': False, 'error': 'Tidak ada'})

        def dub(self, method):
            """/api/dub/<PC>/<action>: one request to that PC's Dubbing panel. Everyone signed in may use every PC (2026-10-12)."""
            u = urlparse(self.path); m = DUB_RE.match(u.path); editor, rest = m.group(1), m.group(2)
            p = self.person()
            if not p: return self.send_json(401, {'ok': False, 'error': 'Silakan masuk dulu.'})
            # a video uploaded from the browser goes to that PC in 8 MB parts (/unggah), everything else is small JSON
            body = self.raw_body(MAX_PART if rest == '/unggah' else MAX_BODY) if method == 'POST' else b''
            if method == 'POST' and rest == '/aksi' and p['peran'] != 'admin':   # 2026-10-15: GPU install and skill rollback are admin-only
                try: op = json.loads(body.decode('utf-8') or '{}').get('op')
                except (ValueError, AttributeError): op = None
                if op in ('gpu', 'kembali'): return self.send_json(403, {'ok': False, 'error': 'Hanya admin.'})
            c = app.dub_status.get(editor)
            if method == 'GET' and rest == '/status' and c and time.time() - c['waktu'] < 120 and app.dub.online(editor):
                app.dub_segarkan(editor)                      # answer with the last known state at once, refresh behind
                try: d = json.loads(c['body'].decode('utf-8'))
                except ValueError: d = None
                if isinstance(d, dict):
                    d['umur'] = round(time.time() - c['waktu'])
                    return self.send_json(200, d)
            t0 = time.time()
            try: a = app.dub.request(editor, method, rest, u.query, body, timeout=180, range_=self.headers.get('Range') if rest == '/berkas' else None)
            except relay_mod.Offline as e:
                return self.send_json(503, {'ok': False, 'error': DUB_OFFLINE if 'belum tersambung' in str(e) else str(e)})
            if method == 'POST' and rest != '/unggah': log(f'dub {editor} {rest} oleh {p["user"]} -> {a["status"]}')
            if method == 'GET' and rest == '/status' and a['status'] == 200: app.dub_simpan_status(editor, a['body'])
            if method == 'GET' and time.time() - t0 > 10: log(f'dub {editor} {rest} lambat dijawab PC: {time.time() - t0:.0f} dtk')
            if method == 'POST' and rest in ('/tambah', '/aksi', '/unggah'): app.dub_segarkan(editor)   # the queue changed
            return self.send_raw(a['status'], a['ctype'], a['body'], kind='api', extra=a.get('headers'))

        def dub_relay(self, path):
            """The Dubbing panels' side: /dub-relay/ambil and /dub-relay/jawab, same key rules as /pc-relay/."""
            editor = self.headers.get('X-OLTI-Editor') or ''
            if not app.dub.check_pc(editor, self.headers.get('X-OLTI-Key') or ''):
                # 2026-10-14 (Gista's PC could not connect and nobody saw why): remember and show the refusal, log it once per 10 min
                why = 'ID PC tidak dikenal' if editor not in app.dub.editors else 'kunci OLTI di PC itu tidak cocok'
                k = editor[:30] or '?'; old = app.dub_tolak.get(k) or {}
                app.dub_tolak[k] = {'waktu': time.time(), 'ip': self.address(), 'alasan': why, 'dicatat': old.get('dicatat', 0)}
                if time.time() - app.dub_tolak[k]['dicatat'] > 600:
                    app.dub_tolak[k]['dicatat'] = time.time(); log(f'panel dubbing ditolak: {k} dari {self.address()} ({why})')
                if len(app.dub_tolak) > 50: app.dub_tolak.pop(next(iter(app.dub_tolak)))
                return self.send_json(403, {'ok': False, 'error': f'Ditolak website: {why}'})
            app.dub_tolak.pop(editor, None)
            b = json.loads((self.raw_body(MAX_ANSWER) or b'{}').decode('utf-8'))
            if path == '/dub-relay/ambil':   # also: the published skill version (panels update when idle) and the series versions
                t = dub_terbaru()
                return self.send_json(200, {'ok': True, 'permintaan': app.dub.take(editor, b.get('versi'), b.get('tunggu') or 25),
                                            'skill': {k: t[k] for k in ('versi', 'sha256', 'ukuran')} if t else None,
                                            'seri': app.seri.versions(),
                                            # 2026-10-15 (PC Gista: name lookup of ZUL-KANTOR gives no IPv4 there, every connection
                                            # waits 21 s): the website's own address this panel reached, so it can connect to it directly
                                            'alamat_web': self.connection.getsockname()[0],
                                            # 2026-10-20: the DeepSeek API key kept on this (admin) PC goes to every signed panel, never logged
                                            'kunci_deepseek': dub_kunci_deepseek()})
            if path == '/dub-relay/seri-ambil': return self.send_json(200, dict(app.seri.get(b.get('nama')), ok=True))
            if path == '/dub-relay/seri-kirim':
                versi, konflik = app.seri.merge(b.get('nama'), b.get('series'), b.get('prompt'), editor)
                if konflik: log(f'seri {str(b.get("nama"))[:60]}: konflik suara dari {editor}: {"; ".join(konflik)[:300]}')
                return self.send_json(200, {'ok': True, 'versi': versi, 'konflik': konflik})
            if path == '/dub-relay/terbit':   # 2026-10-14: the admin PC publishes its skill by itself when its VERSION goes up
                if editor != 'MANAGER': return self.send_json(403, {'ok': False, 'error': 'Hanya PC admin yang boleh menerbitkan.'})
                import base64
                data = base64.b64decode(b.get('paket') or ''); t = dub_terbaru()
                info = dub_simpan(data, b.get('catatan') or 'Diterbitkan otomatis dari PC admin.', editor, 'otomatis') if not t or versi_angka(b.get('versi')) > versi_angka(t.get('versi')) else None
                if not info: return self.send_json(409, {'ok': False, 'error': 'Versi itu tidak lebih baru dari yang sudah terbit.', 'terbaru': t})
                log(f'skill dubbing {info["versi"]} diterbitkan otomatis dari {editor}')
                return self.send_json(200, {'ok': True, 'terbaru': info})
            if path == '/dub-relay/kabar':   # a dubbing finished / failed on that PC -> Telegram (owner + that editor)
                label = api_mod.EDITOR_LABEL.get(editor, editor)
                text = f'Dubbing {str(b.get("status", ""))[:20]}: {str(b.get("tag", ""))[:80]} ({label})' + (f'\n{str(b.get("pesan"))[:500]}' if b.get('pesan') else '')
                return self.send_json(200, {'ok': True, 'telegram': app.tg.send(editor, text)})
            if path == '/dub-relay/paket':   # the published skill package itself
                t = dub_terbaru(); f = DUB_PAKET / f"{t['versi']}.zip" if t else None
                if not f or not f.is_file(): return self.send_json(404, {'ok': False, 'error': 'Belum ada paket yang diterbitkan'})
                log(f'paket skill {t["versi"]} diunduh oleh {editor}')
                return self.send_raw(200, 'application/zip', f.read_bytes(), kind='api')
            if path == '/dub-relay/jawab': return self.send_json(200, {'ok': app.dub.answer(editor, b.get('id'), b.get('status'), b.get('ctype'), b.get('body'), b.get('headers'))})
            return self.send_json(404, {'ok': False, 'error': 'Tidak ada'})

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
                if PC_RE.match(path): return self.pc('GET')
                if DUB_RE.match(path): return self.dub('GET')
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
                if path == '/api/saya': return self.send_json(200, {'ok': True, 'masuk': bool(p), 'saya': app.api.me(p) if p else None, 'situs': app.cfg['nama_situs'], 'versi': VERSI})
                if not p: return self.send_json(401, {'ok': False, 'error': 'Silakan masuk dulu.'})
                if path == '/api/dasbor': return self.send_json(200, dict(app.api.dashboard(p), ok=True))
                if path == '/api/riwayat': return self.send_json(200, dict(app.api.history(p, q.get('editor')), ok=True))
                if path == '/api/naskah': return self.send_json(200, dict(app.api.scripts(p), ok=True))
                if path == '/api/kandidat': return self.send_json(200, dict(app.api.candidates(p), ok=True))
                if path == '/api/pc':   # the PCs this person may open, connected or not
                    st = app.relay.state()
                    pcs = [dict(st.get(e, {}), id=e, label=l, boleh_ubah=pc_allowed(p, e, 'POST')) for e, l in api_mod.EDITOR_LABEL.items() if pc_allowed(p, e, 'GET')]
                    return self.send_json(200, {'ok': True, 'pc': pcs})
                if path == '/api/dub/pc':   # every PC with its Dubbing panel state (no per-editor limits for Dubbing)
                    st = app.dub.state()
                    tolak = {k: {x: v[x] for x in ('waktu', 'ip', 'alasan')} for k, v in list(app.dub_tolak.items()) if time.time() - v['waktu'] < 3600}
                    return self.send_json(200, {'ok': True, 'terbaru': dub_terbaru(), 'admin': p['peran'] == 'admin', 'telegram': app.tg.ready(),
                                                'ditolak_lain': {k: v for k, v in tolak.items() if k not in api_mod.EDITOR_LABEL},
                                                'pc': [dict(st.get(e, {}), id=e, label=l, ditolak=tolak.get(e)) for e, l in api_mod.EDITOR_LABEL.items()]})
                if path == '/api/dub/seri': return self.send_json(200, {'ok': True, 'seri': app.seri.overview()})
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
                if path.startswith('/pc-relay/'): return self.pc_relay(path)
                if path.startswith('/dub-relay/'): return self.dub_relay(path)
                if PC_RE.match(path): return self.pc('POST')
                if DUB_RE.match(path): return self.dub('POST')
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
                if path == '/api/dub-terbit':   # admin: publish the Dubbing skill of one PC (its panel sends its own skill folder)
                    if p['peran'] != 'admin': raise PermissionError('Hanya admin.')
                    pc = str(b.get('pc') or '')
                    if pc not in api_mod.EDITOR_LABEL: raise ValueError('PC tidak dikenal.')
                    try: a = app.dub.request(pc, 'GET', '/paket', '', b'', timeout=180)
                    except relay_mod.Offline as e: return self.send_json(503, {'ok': False, 'error': DUB_OFFLINE if 'belum tersambung' in str(e) else str(e)})
                    if a['status'] != 200: return self.send_json(502, {'ok': False, 'error': 'PC tidak bisa membuat paket.'})
                    info = dub_simpan(a['body'], b.get('catatan'), pc, p['user'])
                    log(f'skill dubbing {info["versi"]} diterbitkan dari {pc} oleh {p["user"]}')
                    return self.send_json(200, {'ok': True, 'terbaru': info})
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

re_token = re.compile(r'/undangan/[^/]+')
OFFLINE_PAGE = ('<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/static/pc_offline.css"></head><body><div class="pesan">'
                '<b>PC ini belum tersambung</b><p>__PESAN__</p><p class="m">Yang perlu menyala di PC itu: aplikasi atau agent OLTI versi v4.0 atau '
                'lebih baru. Halaman ini dicoba lagi otomatis setiap 15 detik.</p></div><script src="/static/pc_offline.js"></script></body></html>').encode('utf-8')

def main():
    cfg = config.load()
    app = App(cfg)
    # 2026-10-15: on Windows SO_REUSEADDR let a second copy listen on the same port (two websites answered at random, a
    # PC's relay and the browser met different copies → Antrean never filled). Exclusive port: a second copy stops here.
    class Server(ThreadingHTTPServer):
        allow_reuse_address = False
        def server_bind(self):
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'): self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            super().server_bind()
    try: srv = Server((cfg['host'], int(cfg['port'])), make_handler(app))
    except OSError as e:
        log(f'website tidak dinyalakan: port {cfg["port"]} sudah dipakai (website lain sudah berjalan?) — {e}'); return
    threading.Thread(target=app.dub_pantau, daemon=True, name='dub_pantau').start()
    log(f'website dinyalakan di {cfg["host"]}:{cfg["port"]}')
    print(f'Website OLTI berjalan di port {cfg["port"]} ({cfg.get("alamat_publik") or "lokal"})', flush=True)
    srv.serve_forever()

if __name__ == '__main__':
    main()
