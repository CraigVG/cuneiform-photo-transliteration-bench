import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("CUNEIFORM_BENCH_DATA",ROOT/"data")).resolve()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(obj):
    return sha(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())

def load(path):
    return json.loads(path.read_text())

def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n")
    tmp.replace(path)
