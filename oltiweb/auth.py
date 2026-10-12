"""People, passwords, invitations and sessions (2026-10-12).

- Everyone has their own account: admin, boss, and one per editor (ava = EDITOR_1 ... aldis = EDITOR_5).
- Nobody else ever types or sees a password: each person opens a one-time invitation link (7 days) once and chooses their
  own login ID (MIN_ID+ characters) and password (MIN_PASSWORD+ characters, setting 'password_minimal'); after that they
  sign in with that ID and password only (2026-10-12, the user's choice).
- Passwords are stored only as scrypt hashes with a random salt; tokens (invitation, session) only as SHA-256 hashes.
- Login: at most FAILS_MAX wrong passwords per FAILS_WINDOW per account and per address, then a pause.
- Sessions end after IDLE_S without use and after MAX_S in total; they survive a restart of the website.
"""
from pathlib import Path
import hashlib, hmac, secrets, threading, time
from . import config

PEOPLE = {   # username: (shown name, role, OLTI editor ID) — roles: admin (everything), boss (sees everything), editor (own work)
    'admin': ('Admin', 'admin', 'MANAGER'), 'boss': ('Boss', 'boss', 'MANAGER'),
    'ava': ('Ava', 'editor', 'EDITOR_1'), 'gista': ('Gista', 'editor', 'EDITOR_2'), 'ardi': ('Ardi', 'editor', 'EDITOR_3'),
    'jati': ('Jati', 'editor', 'EDITOR_4'), 'aldis': ('Aldis', 'editor', 'EDITOR_5'),
}
MIN_PASSWORD = 5   # the user's choice for the office LAN; raise it (config 'password_minimal') before the website faces the internet
MIN_ID, MAX_ID = 3, 30
import re as _re
ID_OK = _re.compile(r'^[A-Za-z0-9._-]+$')
INVITE_S = 7 * 86400
IDLE_S, MAX_S = 12 * 3600, 7 * 86400
FAILS_MAX, FAILS_WINDOW = 5, 15 * 60
SCRYPT = dict(n=2 ** 14, r=8, p=1, dklen=32)

def _h(token): return hashlib.sha256(token.encode()).hexdigest()

class Auth:
    def __init__(self, data_dir=None, clock=time.time, min_password=None):
        self.dir = Path(data_dir or config.DATA); self.now = clock; self.lock = threading.Lock(); self.fails = {}
        self.min_password = int(min_password or config.load().get('password_minimal') or MIN_PASSWORD)
        self.users_f, self.invites_f, self.sessions_f = self.dir / 'pengguna.json', self.dir / 'undangan.json', self.dir / 'sesi.json'
        users = config.load_json(self.users_f, {})
        for u, (name, role, ed) in PEOPLE.items():   # the fixed people; a password is set only through an invitation
            users.setdefault(u, {'nama': name, 'peran': role, 'editor': ed, 'hash': '', 'salt': '', 'aktif': True})
            users[u].update(nama=name, peran=role, editor=ed)
        self.users = users; config.save_json(self.users_f, users)

    # ----- passwords -----
    @staticmethod
    def hash_password(password, salt=None):
        salt = salt or secrets.token_hex(16)
        return hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt), **SCRYPT).hex(), salt

    def check_password(self, user, password):
        u = self.users.get(user)
        if not u or not u.get('hash') or not u.get('aktif', True): return False
        h, _ = self.hash_password(password, u['salt'])
        return hmac.compare_digest(h, u['hash'])

    # ----- invitations -----
    def invite(self, user):
        if user not in self.users: raise ValueError('Pengguna tidak dikenal')
        token = secrets.token_urlsafe(24)
        with self.lock:
            inv = {k: v for k, v in config.load_json(self.invites_f, {}).items() if v['sampai'] > self.now() and v['user'] != user}
            inv[_h(token)] = {'user': user, 'sampai': self.now() + INVITE_S}; config.save_json(self.invites_f, inv)
        return token

    def invitation(self, token):
        v = config.load_json(self.invites_f, {}).get(_h(str(token)))
        return v['user'] if v and v['sampai'] > self.now() else None

    def slot_of(self, login_id):
        lid = str(login_id or '').strip().lower()
        return next((k for k, v in self.users.items() if (v.get('login_id') or '').lower() == lid), None)

    def accept(self, token, password, login_id=None):
        if len(password) < self.min_password: raise ValueError(f'Password minimal {self.min_password} karakter.')
        with self.lock:
            inv = config.load_json(self.invites_f, {}); v = inv.get(_h(str(token)))
            if not v or v['sampai'] <= self.now(): raise ValueError('Tautan undangan tidak berlaku lagi. Minta tautan baru ke admin.')
            lid = str(login_id if login_id is not None else self.users[v['user']].get('login_id') or v['user']).strip()
            if not MIN_ID <= len(lid) <= MAX_ID or not ID_OK.match(lid):
                raise ValueError(f'ID minimal {MIN_ID} karakter (huruf, angka, titik, garis bawah atau strip, tanpa spasi).')
            other = self.slot_of(lid)
            if other and other != v['user']: raise ValueError('ID ini sudah dipakai orang lain. Pilih ID lain.')
            inv.pop(_h(str(token)))
            h, salt = self.hash_password(password)
            self.users[v['user']].update(login_id=lid, hash=h, salt=salt, aktif=True, diatur=self.now()); config.save_json(self.users_f, self.users)
            config.save_json(self.invites_f, inv)
            self._drop_sessions(v['user'])
        return v['user']

    # ----- login -----
    def _blocked(self, key):
        t = [x for x in self.fails.get(key, []) if self.now() - x < FAILS_WINDOW]; self.fails[key] = t
        return len(t) >= FAILS_MAX

    def login(self, login_id, password, address=''):
        lid = str(login_id or '').strip().lower(); user = self.slot_of(lid) or ''
        keys = ('u:' + lid, 'a:' + str(address))
        with self.lock:
            if any(self._blocked(k) for k in keys): raise ValueError('Terlalu banyak percobaan. Coba lagi 15 menit lagi.')
        if not self.check_password(user, str(password or '')):
            with self.lock:
                for k in keys: self.fails.setdefault(k, []).append(self.now())
            raise ValueError('ID atau password salah.')
        with self.lock:
            for k in keys: self.fails.pop(k, None)
            token = secrets.token_urlsafe(32)
            ses = self._sessions(); ses[_h(token)] = {'user': user, 'dibuat': self.now(), 'dipakai': self.now()}
            config.save_json(self.sessions_f, ses)
        return token

    def _sessions(self):
        now = self.now()
        return {k: v for k, v in config.load_json(self.sessions_f, {}).items() if now - v['dipakai'] < IDLE_S and now - v['dibuat'] < MAX_S}

    def _drop_sessions(self, user):
        config.save_json(self.sessions_f, {k: v for k, v in self._sessions().items() if v['user'] != user})

    def session(self, token):
        """The person of a valid session (and the session is refreshed), else None."""
        if not token: return None
        with self.lock:
            ses = self._sessions(); s = ses.get(_h(token))
            if not s or not self.users.get(s['user'], {}).get('aktif', True): return None
            if self.now() - s['dipakai'] > 60: s['dipakai'] = self.now(); config.save_json(self.sessions_f, ses)
            u = self.users[s['user']]
            return {'user': s['user'], 'login_id': u.get('login_id', ''), 'nama': u['nama'], 'peran': u['peran'], 'editor': u['editor']}

    def logout(self, token):
        with self.lock:
            ses = self._sessions(); ses.pop(_h(str(token)), None); config.save_json(self.sessions_f, ses)

    def overview(self):
        """For the admin: who has set a password (never the hash)."""
        return [{'user': k, 'login_id': v.get('login_id', ''), 'nama': v['nama'], 'peran': v['peran'], 'editor': v['editor'], 'siap': bool(v.get('hash')), 'aktif': v.get('aktif', True)}
                for k, v in self.users.items()]
