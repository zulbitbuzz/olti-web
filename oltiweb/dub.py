"""Dubbing CN→KO, shared parts kept by the website (2026-10-14).

Seri      one series book per series for every PC (the user: the same character must keep the same voice on every PC).
          Each PC's panel pulls changed series and sends what Claude added. Merging only ADDS: a name, term or role that
          already exists is never changed (a different voice from a PC is reported as a conflict, the stored one stays).
Telegram  short notes when a dubbing finishes or fails, through the OLTI bot (token stored by OLTI with Windows DPAPI
          in <OLTI admin>/server_lan/telegram.dpapi, chats in telegram.json). Without a paired owner chat nothing is sent.
"""
import ctypes, json, re, threading, time, urllib.parse, urllib.request
from pathlib import Path
from . import config


def safe_name(n):
    n = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', '_', str(n or '')).strip(' .')[:80]
    if not n or n in ('.', '..'): raise ValueError('Nama seri tidak sah.')
    return n


class Seri:
    def __init__(self, folder):
        self.dir = Path(folder); self.lock = threading.Lock()

    def _meta(self, d): return config.load_json(d / 'meta.json', {'versi': 0})

    def versions(self):
        if not self.dir.is_dir(): return {}
        return {d.name: self._meta(d).get('versi', 0) for d in self.dir.iterdir() if (d / 'series.json').is_file()}

    def get(self, name):
        d = self.dir / safe_name(name)
        if not (d / 'series.json').is_file(): raise ValueError('Seri tidak ada.')
        p = d / '썸네일_프롬프트.md'
        return {'nama': d.name, 'series': config.load_json(d / 'series.json', {}), 'prompt': p.read_text(encoding='utf-8') if p.is_file() else '',
                'versi': self._meta(d).get('versi', 0)}

    def overview(self):
        out = []
        if not self.dir.is_dir(): return out
        for d in sorted(self.dir.iterdir()):
            if not (d / 'series.json').is_file(): continue
            s, m = config.load_json(d / 'series.json', {}), self._meta(d)
            out.append({'seri': d.name, 'judul': s.get('title', ''), 'nama': s.get('names', {}), 'istilah': len(s.get('terms') or {}),
                        'cast': s.get('cast', {}), 'prompt': (d / '썸네일_프롬프트.md').is_file(), 'versi': m.get('versi', 0),
                        'waktu': m.get('waktu', ''), 'dari': m.get('dari', ''), 'konflik': m.get('konflik', [])[-5:]})
        return out

    def merge(self, name, incoming, prompt, who):
        """Add what is new; never change what exists. Returns (version, conflicts)."""
        if not isinstance(incoming, dict): raise ValueError('series.json tidak sah.')
        d = self.dir / safe_name(name)
        with self.lock:
            cur = config.load_json(d / 'series.json', {}) if (d / 'series.json').is_file() else {}
            new, konflik = json.loads(json.dumps(cur)), []
            for key in ('names', 'terms', 'cast'):
                have = dict(new.get(key) or {})
                for k, v in (incoming.get(key) or {}).items():
                    if k not in have: have[k] = v
                    elif key == 'cast' and isinstance(v, dict) and isinstance(have[k], dict):
                        if v.get('voice') and v.get('voice') != have[k].get('voice'):
                            konflik.append(f'{k}: tetap {have[k].get("voice")} (PC {who} mengirim {v.get("voice")})')
                        for f, fv in v.items():            # 2026-10-16: new fields on a known role (act_fixed, look, why) are added, never changed
                            if f not in have[k]: have[k] = dict(have[k], **{f: fv})
                new[key] = have
            for k, v in incoming.items():
                if k not in new or (k in ('title', 'note') and not new.get(k)): new[k] = v
            pp = d / '썸네일_프롬프트.md'
            add_prompt = bool(prompt and str(prompt).strip()) and not pp.is_file()
            m = self._meta(d) if d.is_dir() else {'versi': 0}
            if new != cur or add_prompt or konflik:
                d.mkdir(parents=True, exist_ok=True)
                if new != cur: config.save_json(d / 'series.json', new)
                if add_prompt: pp.write_text(str(prompt), encoding='utf-8')
                if new != cur or add_prompt: m['versi'] = m.get('versi', 0) + 1
                m.update(waktu=time.strftime('%Y-%m-%d %H:%M'), dari=who, konflik=(m.get('konflik', []) + konflik)[-20:])
                config.save_json(d / 'meta.json', m)
            return m.get('versi', 0), konflik


class _Blob(ctypes.Structure):
    _fields_ = [('size', ctypes.c_uint32), ('data', ctypes.POINTER(ctypes.c_ubyte))]


def dpapi_open(data):
    """Windows DPAPI (this Windows user only), the same way OLTI stores its secrets."""
    buf = ctypes.create_string_buffer(data)
    src, out = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte))), _Blob()
    if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(out)):
        raise RuntimeError('DPAPI gagal')
    try: return ctypes.string_at(out.data, out.size)
    finally: ctypes.windll.kernel32.LocalFree(out.data)


class Telegram:
    def __init__(self, olti_folder, log=lambda m: None):
        self.dir = Path(olti_folder) / 'server_lan' if olti_folder else None
        self.log = log

    def _state(self): return config.load_json(self.dir / 'telegram.json', {}) if self.dir else {}

    def _token(self):
        try: return dpapi_open((self.dir / 'telegram.dpapi').read_bytes()).decode() if self.dir and (self.dir / 'telegram.dpapi').is_file() else ''
        except Exception: return ''

    def ready(self): return bool(self._state().get('chat_id') and self._token())

    def send(self, editor, text):
        """Owner chat + that PC's editor chat (when paired). In the background; never logs the token."""
        st, token = self._state(), self._token()
        chats = [c for c in {str(st.get('chat_id') or ''), str((st.get('editor_chat') or {}).get(editor) or '')} if c]
        if not token or not chats: return False
        def go():
            for c in chats:
                try:
                    req = urllib.request.Request(f'https://api.telegram.org/bot{token}/sendMessage', method='POST',
                                                 data=urllib.parse.urlencode({'chat_id': c, 'text': text[:3900], 'disable_web_page_preview': 'true'}).encode())
                    urllib.request.urlopen(req, timeout=20).read()
                except Exception as e: self.log(f'telegram dubbing gagal: {type(e).__name__}')
        threading.Thread(target=go, daemon=True).start(); return True
