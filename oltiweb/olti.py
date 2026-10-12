"""Talks to the OLTI LAN server with the same protocol the OLTI app uses (2026-10-12).

The master key comes from the OLTI admin copy's bridge_v4.json (read at start, kept in memory, never logged or sent to
a browser); an editor's key is HMAC-SHA256(master, 'OLTI-V3:' + editor), exactly as lan_server derives it. Calls never
send 'versi', so the website is never mistaken for an editor PC being online on the Dasbor.
"""
from pathlib import Path
import hashlib, hmac, json, urllib.request

class OltiError(Exception): pass

class Olti:
    def __init__(self, server_url, admin_folder=None, master=None, opener=None):
        self.url = server_url
        if master is None:
            cfg = json.loads((Path(admin_folder) / 'bridge_v4.json').read_text(encoding='utf-8-sig'))
            master = cfg.get('bridge_key') or ''
        if not master: raise OltiError('Kunci server OLTI tidak ditemukan di folder admin.')
        self._master = master; self._open = opener or self._post

    def key(self, editor):
        if editor == 'MANAGER': return self._master
        return hmac.new(self._master.encode(), ('OLTI-V3:' + editor).encode(), hashlib.sha256).hexdigest()

    def _post(self, body, timeout):
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode('utf-8'))

    def call(self, editor, action, timeout=30, **params):
        body = dict(params, action=action, editor=editor, key=self.key(editor), protocol=3, worker='WEB')
        try: r = self._open(body, timeout)
        except OSError as e: raise OltiError(f'Server OLTI tidak menjawab ({type(e).__name__}). Pastikan PC server menyala.') from None
        if not isinstance(r, dict): raise OltiError('Jawaban server OLTI tidak dikenal.')
        if r.get('ok') is False: raise OltiError(str(r.get('error') or 'Server OLTI menolak permintaan.'))
        return r
