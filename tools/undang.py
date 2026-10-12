"""Make a one-time invitation link for a person (admin tool, run on the server PC):

  python tools/undang.py admin        prints the link; the person opens it and sets their own password (valid 7 days)
  python tools/undang.py --daftar     who has set a password

The link is shown only here (the token itself is stored only as a hash)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oltiweb import auth, config

a = auth.Auth(); cfg = config.load()
if len(sys.argv) < 2: sys.exit(__doc__)
if sys.argv[1] == '--daftar':
    for u in a.overview(): print(f"{u['user']:8} {u['nama']:7} {u['peran']:7} {'siap' if u['siap'] else 'belum mengatur password'}")
    sys.exit()
user = sys.argv[1].strip().lower()
token = a.invite(user)
base = cfg.get('alamat_publik') or f"http://localhost:{cfg['port']}"
print(f"Tautan undangan untuk {a.users[user]['nama']} (berlaku {auth.INVITE_S // 86400} hari, sekali pakai):\n{base}/undangan/{token}")
