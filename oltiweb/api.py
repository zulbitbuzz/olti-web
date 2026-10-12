"""Data of the website pages (2026-10-12). Every answer is filtered by the person's role: an editor only ever gets their
own work (the call is made with that editor's own key, so the LAN server itself limits it), admin and boss see all."""
import re, threading, time
from .olti import OltiError

# the same column order as the OLTI app (app_server.py)
KANDIDAT = ['pilih', 'job', 'skor', 'views', 'channel', 'judul', 'url', 'tanggal', 'film', 'tahun', 'keyakinan', 'bukti',
            'hook_ko', 'hook_id', 'status', 'video_id', 'harian', 'relatif', 'waktu', 'catatan', 'editor']
NASKAH = ['job', 'video_id', 'url', 'status', 'sumber', 'naskah_ko', 'naskah_ja', 'naskah_id', 'banner_ko', 'judul_ko',
          'deskripsi_ko', 'publikasi_id', 'catatan', 'waktu', 'folder', 'editor', 'judul_dipilih', 'banner_dipilih', 'kode',
          'naskah_en', 'publikasi_en', 'hashtag']
RIWAYAT = ['job', 'jenis', 'status', 'mulai', 'selesai', 'ditulis', 'pesan', 'editor']
EDITOR_LABEL = {'MANAGER': 'Admin', 'EDITOR_1': 'Editor[1]Ava', 'EDITOR_2': 'Editor[2]Gista', 'EDITOR_3': 'Editor[3]Ardi',
                'EDITOR_4': 'Editor[4]Jati', 'EDITOR_5': 'Editor[5]Aldis'}
EDITOR_LANGS = {'MANAGER': ['ko', 'ja', 'en'], 'EDITOR_1': ['ko', 'ja'], 'EDITOR_2': ['ko', 'ja'], 'EDITOR_3': ['ko', 'ja'],
                'EDITOR_4': ['en'], 'EDITOR_5': ['en']}
CODE = re.compile(r'\[([A-Z]\d?-(?:\d{3}|\d{2}[a-z]{3}\d{4}-\d{2})[^\]]*)\]|[\\/]([A-Z]\d?-(?:\d{3}|\d{2}[a-z]{3}\d{4}-\d{2}) [^\\/]+)[\\/]HASIL')

def clean(v): return v[1:] if isinstance(v, str) and v.startswith("'") else v
def rows_as(fields, rows): return [dict(zip(fields, [clean(x) for x in r])) for r in rows]
def all_access(person): return person['peran'] in ('admin', 'boss')

class Api:
    def __init__(self, olti, ttl=3.0, clock=time.monotonic):
        self.o = olti; self.ttl = ttl; self.now = clock; self.cache = {}; self.lock = threading.Lock()

    def _list(self, editor, what):
        k = (editor, what)
        with self.lock:
            hit = self.cache.get(k)
            if hit and self.now() - hit[0] < self.ttl: return hit[1]
        r = self.o.call(editor, 'list', what=what)
        with self.lock: self.cache[k] = (self.now(), r)
        return r

    def forget(self):
        with self.lock: self.cache.clear()

    # ----- pages -----
    def me(self, person):
        return dict(person, label=EDITOR_LABEL.get(person['editor'], person['editor']), bahasa=EDITOR_LANGS.get(person['editor'], ['ko']),
                    editors=[{'id': e, 'label': l} for e, l in EDITOR_LABEL.items()])

    def dashboard(self, person):
        if not all_access(person): raise PermissionError('Dasbor hanya untuk admin dan boss.')
        r = self._list('MANAGER', 'dasbor'); rows = rows_as(RIWAYAT, r.get('rows', []))
        for x in rows:
            m = CODE.search(str(x.get('pesan') or '')); x['kode'] = (m.group(1) or m.group(2)).strip() if m else ''
            x['editor_label'] = EDITOR_LABEL.get(x.get('editor'), x.get('editor'))
        panels = [dict(p, label=EDITOR_LABEL.get(p['editor'], p['editor'])) for p in r.get('panels', [])]
        return {'panels': panels, 'rows': rows[-500:][::-1], 'waktu': time.time()}

    def history(self, person, editor=None):
        if all_access(person):
            rows = self.dashboard(person)['rows']
            return {'rows': [x for x in rows if not editor or x.get('editor') == editor]}
        r = self._list(person['editor'], 'riwayat'); rows = rows_as(RIWAYAT, r.get('rows', []))[::-1]
        for x in rows:
            m = CODE.search(str(x.get('pesan') or '')); x['kode'] = (m.group(1) or m.group(2)).strip() if m else ''
        return {'rows': rows, 'status': r.get('status')}

    def scripts(self, person):
        if all_access(person): rows = rows_as(NASKAH, self._list('MANAGER', 'naskah_semua').get('rows', []))
        else: rows = rows_as(NASKAH, self._list(person['editor'], 'naskah').get('rows', []))
        rows = [dict(x, sumber='', editor_label=EDITOR_LABEL.get(x.get('editor'), x.get('editor') or '')) for x in rows if x.get('video_id')]
        return {'rows': rows[::-1]}

    def candidates(self, person):
        ed = 'MANAGER' if all_access(person) else person['editor']
        rows = rows_as(KANDIDAT, self._list(ed, 'kandidat').get('rows', []))
        return {'rows': rows[::-1]}
