"""Settings of the website (config.json, never in Git). Paths are relative to the website folder so the whole folder can
move to another PC; the OLTI admin folder and the LAN server address are settings, never written into the code."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
DEFAULTS = {'nama_situs': 'Bitbuzz OLTI', 'host': '0.0.0.0', 'port': 8080, 'alamat_publik': '',
            'olti_server': 'http://127.0.0.1:47910/olti', 'olti_folder_admin': '', 'https_saja': False}

def load(path=None):
    p = Path(path) if path else ROOT / 'config.json'
    try: c = json.loads(p.read_text(encoding='utf-8-sig'))
    except FileNotFoundError: c = {}
    out = dict(DEFAULTS); out.update({k: v for k, v in c.items() if not k.startswith('_')})
    return out

def save_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp'); tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding='utf-8'); tmp.replace(path)

def load_json(path, default):
    try: return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError): return default
