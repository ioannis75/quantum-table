"""Saved model answers: a question that was answered once is answered again from disk, without the model.

Key = mode (quick/deep) + language + the cards the plan chose + the question text (lower case, no punctuation).
The "better answer" (deep) ignores the small model's text, so it has one saved answer per question too.
Stored in out/answer_cache.jsonl (one line per answer, easy to read or to delete). Switch off with ANSWER_CACHE=off;
to forget everything, delete that file (or run prewarm.bat again after changing the model).
"""
import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "out" / "answer_cache.jsonl"
_lock = threading.Lock()
_mem = {}
_loaded = [False]


def enabled():
    return os.environ.get("ANSWER_CACHE", "on").strip().lower() not in ("off", "0", "false", "no")


def key(mode, p, msg):
    q = re.sub(r"[\W_]+", " ", (msg or "").lower()).strip()
    raw = "|".join([mode, p.get("language", ""), ",".join(p.get("cards", [])[:2]), q])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def _load():
    if _loaded[0]:
        return
    _loaded[0] = True
    try:
        for line in FILE.read_text("utf-8").splitlines():
            try:
                e = json.loads(line)
                _mem[e["k"]] = e
            except Exception:
                pass
    except Exception:
        pass


def get(mode, p, msg):
    """The saved text, or None."""
    if not enabled() or not p.get("cards"):
        return None
    with _lock:
        _load()
        e = _mem.get(key(mode, p, msg))
    return e["text"] if e else None


def put(mode, p, msg, text, model=None):
    text = (text or "").strip()
    if not enabled() or not p.get("cards") or len(text) < 20:
        return
    e = {"k": key(mode, p, msg), "mode": mode, "lang": p.get("language"), "cards": p["cards"][:2],
         "q": (msg or "")[:300], "text": text, "model": model, "t": int(time.time())}
    with _lock:
        _load()
        _mem[e["k"]] = e
        try:
            FILE.parent.mkdir(exist_ok=True)
            with FILE.open("a", encoding="utf-8") as f:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        except Exception:
            pass


def size():
    with _lock:
        _load()
        return len(_mem)
