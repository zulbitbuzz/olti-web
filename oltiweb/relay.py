"""The OLTI app of each PC, opened from the website (2026-10-12).

Every PC's worker (OLTI v4.0+, web_relay.py) asks the website for work with a long request (/pc-relay/ambil, held up
to ~25 s). A person's request for that PC's app is put in its queue, handed out with the next ask, run by the PC on its
own local app server, and the answer comes back (/pc-relay/jawab). Nothing ever connects INTO a PC, so this keeps
working when the website moves to another PC, a VPS or a domain. PCs prove who they are with their editor key
(HMAC of the OLTI master key); the key is compared in constant time and never logged.
"""
import base64, hmac, threading, time, uuid, zlib

ONLINE_S = 45          # a PC that asked within this time counts as connected
MAX_TAKE = 8

class Offline(Exception): pass

class Relay:
    def __init__(self, key_for, editors, clock=time.time):
        self.key_for, self.editors, self.now = key_for, set(editors), clock
        self.cv = threading.Condition()
        self.queue = {e: [] for e in editors}
        self.waiting = {}            # request id -> {'done': Event, 'answer': dict|None, 'editor': e}
        self.seen = {}               # editor -> last ask time
        self.version = {}            # editor -> OLTI version the PC reported
        self.ips = {}                # editor -> the PC's own IPv4 addresses (OLTI v4.2+): a browser there is 'on that PC'

    # ----- the PC side -----
    def check_pc(self, editor, key):
        if editor not in self.editors or not key: return False
        return hmac.compare_digest(str(key), self.key_for(editor))

    def take(self, editor, version, wait, ips=None):
        """A PC asks for work: returns waiting requests at once, else waits up to `wait` seconds."""
        end = self.now() + max(0.0, min(float(wait or 0), 30.0))
        with self.cv:
            self.seen[editor] = self.now()
            if version: self.version[editor] = str(version)[:20]
            if isinstance(ips, list): self.ips[editor] = {str(i)[:45] for i in ips[:16]}
            while not self.queue[editor]:
                left = end - self.now()
                if left <= 0: break
                self.cv.wait(min(left, 5)); self.seen[editor] = self.now()
            out, self.queue[editor] = self.queue[editor][:MAX_TAKE], self.queue[editor][MAX_TAKE:]
            self.seen[editor] = self.now()
            return out

    def answer(self, editor, rid, status, ctype, body_b64, headers=None, z=False):
        with self.cv:
            w = self.waiting.get(rid)
            if not w or w['editor'] != editor: return False   # a PC can only answer its own requests
            try: data = base64.b64decode(body_b64 or '')
            except ValueError: data = b''
            if z:   # OLTI v4.3+ packs big text answers
                try: data = zlib.decompress(data)
                except zlib.error: data = b''
            extra = {k: str(v)[:100] for k, v in (headers or {}).items() if k in ('Content-Range', 'Accept-Ranges')} if isinstance(headers, dict) else {}
            w['answer'] = {'status': int(status or 502), 'ctype': str(ctype or 'application/octet-stream')[:100], 'body': data, 'headers': extra}
            w['done'].set(); return True

    # ----- the website side -----
    def online(self, editor): return self.now() - self.seen.get(editor, 0) < ONLINE_S

    def state(self):
        return {e: {'tersambung': self.online(e), 'versi': self.version.get(e), 'terlihat': self.seen.get(e)} for e in sorted(self.editors)}

    def on_pc(self, editor, address, own=()):
        """The browser making this request runs on that PC itself (its address is one of the PC's own; a browser on the
        website's own computer comes as 127.0.0.1 and counts by the website's addresses)."""
        mine = self.ips.get(editor) or set()
        if address in ('127.0.0.1', '::1', 'localhost'): return bool(mine & set(own))
        return address in mine

    def request(self, editor, method, path, query='', body=b'', timeout=120, range_=None, lokal=False):
        """Run one app request on that PC; returns {'status', 'ctype', 'body'}. Raises Offline."""
        if not self.online(editor): raise Offline('PC ini belum tersambung ke website (mati, OLTI tertutup, atau belum versi v4.0).')
        rid = uuid.uuid4().hex
        w = {'done': threading.Event(), 'answer': None, 'editor': editor}
        item = {'id': rid, 'method': method, 'path': path, 'query': query, 'body': base64.b64encode(body or b'').decode('ascii') if body else ''}
        if range_: item['range'] = str(range_)[:100]
        if lokal: item['lokal'] = True
        with self.cv:
            self.waiting[rid] = w; self.queue[editor].append(item); self.cv.notify_all()
        try:
            if not w['done'].wait(timeout):
                with self.cv:
                    if item in self.queue[editor]: self.queue[editor].remove(item)
                raise Offline('PC ini tidak menjawab tepat waktu. Coba lagi sebentar lagi.')
            return w['answer']
        finally:
            with self.cv: self.waiting.pop(rid, None)
