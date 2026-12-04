"""Grounded prompt, Ollama call (LAN only, never a cloud API), validation, rule-based fallback, log."""
import json
import os
import threading
import time
from pathlib import Path

import httpx

from .plan import CARDS, NMR_BOX, plan as make_plan

HERE = Path(__file__).parent
LOG = HERE.parent / "out" / "professor_log.jsonl"
SYSTEM = {l: (HERE / f"system_{l}.txt").read_text("utf-8") for l in ("el", "en")}
NO_MODEL = {"el": "απάντηση χωρίς μοντέλο", "en": "answer without a model"}
NOT_COVERED = {"el": "Δεν το καλύπτω με τις κάρτες που έχω. Οι πιο κοντινές κάρτες:",
               "en": "I don't cover this with the cards I have. The closest cards:"}


def ollama_urls():
    urls = [os.environ.get("OLLAMA_URL", "").strip(), "http://127.0.0.1:11434"]
    return [u.rstrip("/") for u in urls if u]


def limit(c, lang):
    return c.get("limit_en") if lang == "en" and c.get("limit_en") else c["limit_el"]


def nmr_box(lang):
    return NMR_BOX["en" if lang == "en" else "el"]


def card_text(cid, lang):
    c = CARDS[cid]
    t = c["title_el"] if lang == "el" else c["title_en"]
    return (f"[{cid}] {t} | rung {c['rung']} | mode {c.get('mode_label', c['mode'])} | engines {', '.join(c['engines'])}\n"
            f"Ερώτηση: {c['question_el']}\nΑπόσπασμα: {c['quote_el']}\nΑναμενόμενο: {c['expected_el']}\nΌριο: {limit(c, lang)}"
            + (f"\nΠλαίσιο NMR (λέξη προς λέξη): {nmr_box(lang)}" if c.get("nmr_box") else ""))


def build_prompt(p, msg, run_record=None):
    parts = ["PLAN:", json.dumps(p, ensure_ascii=False), "CARDS:"] + [card_text(c, p["language"]) for c in p["cards"]]
    if run_record:
        parts += ["RUN RECORD:", json.dumps(run_record, ensure_ascii=False)[:1500]]
    parts += ["STUDENT:", msg]
    return "\n".join(parts)


PREFERRED = ["qwen3:1.7b", "qwen3.5:2b", "qwen3:0.6b", "qwen3.5:0.8b", "llama3.2:1b", "gemma3:1b", "qwen3:4b", "qwen3.5:4b", "llama3.2:3b", "gemma3:4b"]
LAST = {"ok": None, "error": None, "model": None, "url": None, "seconds": None}  # shown on the instructor page


def _timeout():
    return float(os.environ.get("OLLAMA_TIMEOUT", "180"))


def installed(url, timeout=3.0):
    return [m["name"] for m in httpx.get(f"{url}/api/tags", timeout=timeout).json().get("models", [])]


def pick_model(names):  # the quick model (kept for the diagnostics page)
    return model_for("quick", names)


def _pick_model_old(names):
    """The model in .env if it is installed (with or without ':latest'), else the best installed small model."""
    want = os.environ.get("OLLAMA_MODEL", "qwen3:1.7b").strip()
    norm = lambda n: n[:-7] if n.endswith(":latest") else n
    have = {norm(n): n for n in names}
    if norm(want) in have:
        return have[norm(want)]
    for cand in PREFERRED:
        if cand in have:
            return have[cand]
    return names[0] if names else None


def call_ollama(system, prompt, timeout=None):
    """Try OLLAMA_URL (if set), then this PC. Never a cloud API."""
    errors = []
    for url in ollama_urls():
        try:
            names = installed(url)
        except Exception as e:
            errors.append(f"{url}: Ollama not reachable ({type(e).__name__})")
            continue
        model = pick_model(names)
        if not model:
            errors.append(f"{url}: Ollama runs but has no model (run: ollama pull qwen3.5:4b)")
            continue
        t0 = time.time()
        try:
            r = httpx.post(f"{url}/api/chat", timeout=timeout or _timeout(), json={
                "model": model, "stream": False, "format": "json", "think": False, "keep_alive": "60m",
                "options": {"temperature": 0.2, "num_ctx": 3072, "num_predict": 300},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            LAST.update(ok=True, error=None, model=model, url=url, seconds=round(time.time() - t0, 1))
            return r.json()["message"]["content"], f"{model} @ {url}"
        except httpx.TimeoutException:
            errors.append(f"{url}: {model} did not answer within {timeout or _timeout():.0f} s (raise OLLAMA_TIMEOUT or use a smaller model)")
        except Exception as e:
            errors.append(f"{url}: {model}: {str(e)[:200]}")
    LAST.update(ok=False, error=" | ".join(errors), seconds=None)
    raise RuntimeError(" | ".join(errors) or "no Ollama address configured")


def diagnose():
    """For the instructor page and check.bat: what is wrong with the model, in plain words."""
    out = []
    for url in ollama_urls():
        row = {"url": url}
        try:
            names = installed(url)
            row.update(reachable=True, installed=names, configured=os.environ.get("OLLAMA_MODEL", "qwen3:1.7b"),
                       will_use=pick_model(names))
            if not names:
                row["fix"] = "Ollama runs but has no model: open Command Prompt and run  ollama pull qwen3.5:4b  (or qwen3:4b)"
        except Exception as e:
            row.update(reachable=False, error=type(e).__name__,
                       fix="Ollama is not running or not installed on this address. Install it from ollama.com and start it (tray icon), then check http://127.0.0.1:11434 in a browser shows 'Ollama is running'.")
        out.append(row)
    return {"targets": out, "last_call": LAST, "timeout_s": _timeout()}


def warm_up():
    """Load the model into memory at start-up (and process the fixed system prompt once, so Ollama can
    reuse it) so the first student does not wait for the load."""
    try:
        for _ in stream_explain(make_plan("Τι είναι το qubit;"), "Τι είναι το qubit;", timeout=900, mode="quick"):
            pass
    except Exception:
        pass


FAST = {l: (HERE / f"fast_{l}.txt").read_text("utf-8").strip() for l in ("el", "en")}
DEEP = {l: (HERE / f"deep_{l}.txt").read_text("utf-8").strip() for l in ("el", "en")}
MODES = {
    # quick: the small model, always loaded, one card, short answer
    "quick": {"env": "OLLAMA_MODEL", "default": "qwen3:1.7b", "keep_alive": "24h",
              "options": {"temperature": 0.3, "num_ctx": 1024, "num_predict": int(os.environ.get("OLLAMA_MAX_TOKENS", "160"))}},
    # deep: the bigger model on request, both cards + the small model's instructions and answer, longer answer;
    # it is unloaded 5 minutes after use so the 8 GB PC is not kept full
    "deep": {"env": "OLLAMA_MODEL_BIG", "default": "qwen3:4b", "keep_alive": "5m",
             "options": {"temperature": 0.3, "num_ctx": 2048, "num_predict": int(os.environ.get("OLLAMA_MAX_TOKENS_BIG", "350"))}},
}
BIG_PREFERRED = ["qwen3:4b", "qwen3.5:4b", "gemma3:4b", "llama3.2:3b", "qwen3:8b", "qwen3.5:9b"]
STATS_FILE = HERE.parent / "out" / "model_stats.json"
# rough starting values for an i5 CPU until the first real runs are measured (tokens/s, load seconds)
DEFAULT_SPEED = {"quick": {"prompt_tps": 60.0, "gen_tps": 9.0, "load_s": 8.0},
                 "deep": {"prompt_tps": 25.0, "gen_tps": 4.0, "load_s": 25.0}}
_deep_lock = threading.Lock()
_deep_waiting = [0]


def _stats():
    try:
        return json.loads(STATS_FILE.read_text("utf-8"))
    except Exception:
        return {}


def _record(model, done):
    """Keep a running average of the measured speed of each model (from Ollama's own timings)."""
    try:
        st = _stats()
        m = st.get(model, {})
        a = 0.3 if m else 1.0
        def upd(k, v):
            if v and v > 0:
                m[k] = round(a * v + (1 - a) * m.get(k, v), 3)
        pe, pd = done.get("prompt_eval_count"), done.get("prompt_eval_duration")
        ec, ed = done.get("eval_count"), done.get("eval_duration")
        upd("prompt_tps", pe / (pd / 1e9) if pe and pd else None)
        upd("gen_tps", ec / (ed / 1e9) if ec and ed else None)
        if done.get("load_duration", 0) > 1e9:      # a real load (not an already loaded model)
            upd("load_s", done["load_duration"] / 1e9)
        m["runs"] = m.get("runs", 0) + 1
        st[model] = m
        STATS_FILE.parent.mkdir(exist_ok=True)
        STATS_FILE.write_text(json.dumps(st, indent=1), "utf-8")
    except Exception:
        pass


def model_for(mode, names):
    want = os.environ.get(MODES[mode]["env"], MODES[mode]["default"]).strip()
    norm = lambda n: n[:-7] if n.endswith(":latest") else n
    have = {norm(n): n for n in names}
    if norm(want) in have:
        return have[norm(want)]
    for cand in (BIG_PREFERRED if mode == "deep" else PREFERRED):
        if cand in have:
            return have[cand]
    return None if mode == "deep" else (names[0] if names else None)


def card_block(cid, lang, full=False):
    """The card as the model sees it: the ready explanation first (small models mostly adapt it)."""
    c = CARDS[cid]
    t = c["title_el" if lang == "el" else "title_en"]
    parts = [f"ΚΑΡΤΑ {cid}: {t} · επίπεδο {c['rung']} · ετικέτα {c.get('mode_label', c['mode'])}", c["explain_el" if lang == "el" else "explain_en"]]
    if c.get("nmr_box"):
        parts.append(f"Πλαίσιο NMR (λέξη προς λέξη): {nmr_box(lang)}")
    if full:
        parts += [f"Πηγή: {c['quote_el']}", f"Αναμενόμενο (ιδανικό): {c['expected_el']}"]
        for f in c.get("facts", []):
            parts.append(f"Αριθμός από υπολογισμό: {f['el' if lang == 'el' else 'en']}")
        if c.get("misconception_el"):
            parts.append(f"Συχνή παρανόηση: {c['misconception_el']}")
        if c.get("qbook"):
            parts.append(f"QBook101 (QWorld, CC BY 4.0): {c['qbook']['note_el' if lang == 'el' else 'note_en']}")
    parts.append(f"Όριο: {limit(c, lang)[:420]}")
    return "\n".join(parts)


def short_card(cid, lang):
    return card_block(cid, lang)


def build_messages(mode, p, msg, prior=None):
    lang = p["language"]
    if mode == "quick":
        user = f"{card_block(p['cards'][0], lang)}\n\nΦΟΙΤΗΤΗΣ: {msg[:500]}"
        return [{"role": "system", "content": FAST[lang]}, {"role": "user", "content": user}]
    cards = "\n\n".join(card_block(c, lang, full=True) for c in p["cards"][:2])
    user = (f"{cards}\n\nΟΔΗΓΙΕΣ ΠΟΥ ΠΗΡΕ ΤΟ ΜΙΚΡΟ ΜΟΝΤΕΛΟ:\n{FAST[lang]}\n\n"
            f"ΑΠΑΝΤΗΣΗ ΤΟΥ ΜΙΚΡΟΥ ΜΟΝΤΕΛΟΥ:\n{(prior or '(καμία)')[:1200]}\n\n"
            f"ΕΠΙΠΕΔΟ ΦΟΙΤΗΤΗ: {p['level']}\nΦΟΙΤΗΤΗΣ: {msg[:500]}")
    return [{"role": "system", "content": DEEP[lang]}, {"role": "user", "content": user}]


def loaded_models(url):
    try:
        return [m["name"] for m in httpx.get(f"{url}/api/ps", timeout=2).json().get("models", [])]
    except Exception:
        return []


def estimate(mode, p, msg, prior=None):
    """Seconds until the answer is complete, from the measured speed of this model on this PC."""
    for url in ollama_urls():
        try:
            names = installed(url)
        except Exception:
            continue
        model = model_for(mode, names)
        if not model:
            return {"available": False, "reason": f"no {mode} model installed (ollama pull {MODES[mode]['default']})"}
        sp = dict(DEFAULT_SPEED[mode], **{k: v for k, v in _stats().get(model, {}).items() if k != "runs"})
        msgs = build_messages(mode, p, msg, prior) if p["cards"] else []
        prompt_tokens = sum(len(m["content"]) for m in msgs) / 3.2
        gen_tokens = MODES[mode]["options"]["num_predict"] * 0.8
        load = 0.0 if model in loaded_models(url) else sp["load_s"]
        one = load + prompt_tokens / sp["prompt_tps"] + gen_tokens / sp["gen_tps"]
        ahead = _deep_waiting[0] if mode == "deep" else 0
        return {"available": True, "model": model, "seconds": round(one * (1 + ahead)), "first_words_s": round(load + prompt_tokens / sp["prompt_tps"]),
                "loaded": load == 0, "ahead": ahead, "measured": bool(_stats().get(model))}
    return {"available": False, "reason": "Ollama not reachable"}


def stream_explain(p, msg, timeout=None, mode="quick", prior=None):
    """Yield the model's explanation piece by piece (plain text, thinking off). Raises if no model."""
    if not p["cards"]:
        return
    if mode == "deep":           # one big-model answer at a time on this PC; others wait their turn
        _deep_waiting[0] += 1
        _deep_lock.acquire()
        _deep_waiting[0] -= 1
    try:
        yield from _stream(p, msg, timeout, mode, prior)
    finally:
        if mode == "deep":
            _deep_lock.release()


def _stream(p, msg, timeout, mode, prior):
    errors = []
    for url in ollama_urls():
        try:
            model = model_for(mode, installed(url))
        except Exception as e:
            errors.append(f"{url}: Ollama not reachable ({type(e).__name__})")
            continue
        if not model:
            errors.append(f"{url}: no {mode} model installed (ollama pull {MODES[mode]['default']})")
            continue
        msgs = build_messages(mode, p, msg, prior)
        if model.startswith("qwen3"):
            msgs[-1]["content"] += " /no_think"      # Qwen3 soft switch: also works on Ollama versions without "think"
        t0, first, inside_think = time.time(), None, False
        try:
            with httpx.stream("POST", f"{url}/api/chat", timeout=httpx.Timeout(timeout or _timeout() * (3 if mode == "deep" else 1), connect=5), json={
                    "model": model, "stream": True, "think": False, "keep_alive": MODES[mode]["keep_alive"],
                    "options": MODES[mode]["options"], "messages": msgs}) as r:
                if r.status_code >= 400:
                    r.read()
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                for line in r.iter_lines():
                    if not line:
                        continue
                    obj = json.loads(line)
                    if obj.get("done"):
                        _record(model, obj)
                    piece = obj.get("message", {}).get("content", "")
                    # drop any <think>...</think> block an older Ollama lets through
                    if "<think>" in piece:
                        inside_think, piece = True, piece.split("<think>")[0]
                    if inside_think:
                        if "</think>" not in piece:
                            continue
                        inside_think, piece = False, piece.split("</think>", 1)[1]
                    if piece:
                        if first is None:
                            first = round(time.time() - t0, 1)
                            LAST.update(first_token_s=first)
                        yield piece
            LAST.update(ok=True, error=None, model=model, url=url, seconds=round(time.time() - t0, 1))
            return
        except httpx.TimeoutException:
            errors.append(f"{url}: {model} did not answer in time")
        except Exception as e:
            errors.append(f"{url}: {model}: {str(e)[:200]}")
    LAST.update(ok=False, error=" | ".join(errors))
    raise RuntimeError(" | ".join(errors) or "no Ollama address configured")


def validate(ans, p):
    """Keep what is grounded, drop the rest (unknown cards, engines not in the plan). Reject only if empty."""
    allowed = {w["engine"] for w in p["where_to_run"]} | {"aer", "nmr_twin"}
    if not isinstance(ans, dict) or not isinstance(ans.get("summary"), str) or not ans["summary"].strip():
        return False
    steps = []
    for st in ans.get("steps") or []:
        if not isinstance(st, dict):
            continue
        if st.get("card") and st["card"] not in CARDS:
            continue
        if st.get("engine") and st["engine"] not in allowed:
            st["engine"] = "aer"
        steps.append(st)
    ans["steps"] = steps
    if ans.get("next") not in CARDS:
        ans["next"] = None
    return True


def rule_based(p):
    lang = p["language"]
    if not p["cards"]:
        names = [f"{c} {CARDS[c]['title_el' if lang == 'el' else 'title_en']}" for c in p["closest"]]
        return {"summary": NOT_COVERED[lang] + " " + "; ".join(names), "steps": [], "check_question": "",
                "next": p["closest"][0] if p["closest"] else None}
    steps = []
    for cid in (p["steps"] or p["cards"]):
        c = CARDS[cid]
        eng = p["where_to_run"][0]["engine"] if (cid == p["cards"][0] and p["where_to_run"]) else "aer"
        steps.append({"title": c["title_el"] if lang == "el" else c["title_en"], "card": cid, "engine": eng,
                      "why": c["quote_el"]})
    c0 = CARDS[p["cards"][0]]
    summary = (f"[{c0['rung']} · {c0.get('mode_label', c0['mode'])}] " + c0["question_el" if lang == "el" else "question_en"] + " " + c0["quote_el"]
               + " — " + limit(c0, lang) + (" " + nmr_box(lang) if c0.get("nmr_box") and c0["id"] != "F01" else ""))
    nxt = next((cid for cid in CARDS if CARDS[cid]["rung"] > c0["rung"] and CARDS[cid]["rung"] != "L4"), None)
    return {"summary": summary, "steps": steps,
            "check_question": ("Τι περιμένεις να δεις; " if lang == "el" else "What do you expect to see? ") + c0["expected_el"],
            "next": nxt}


def _json(raw):
    try:
        return json.loads(raw)
    except Exception:
        i, j = raw.find("{"), raw.rfind("}")
        return json.loads(raw[i:j + 1]) if i >= 0 < j else None


def log(entry):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:  # no student names: only the message text and the answer
        f.write(json.dumps({"t": time.time(), **entry}, ensure_ascii=False) + "\n")


def ask(msg, run_record=None, use_model=True):
    t0 = time.time()
    p = make_plan(msg)
    out = {"plan": p, "model": None, "fallback": None}
    if use_model and p["cards"]:
        prompt = build_prompt(p, msg, run_record)
        try:
            raw, who = call_ollama(SYSTEM[p["language"]], prompt)
            ans = _json(raw)
            if validate(ans, p):
                out.update(answer=ans, model=who)
            else:
                out["fallback"] = "invalid model answer"
        except Exception as e:
            out["fallback"] = str(e)[:200]
    if "answer" not in out:
        out["answer"] = rule_based(p)
        out["label"] = NO_MODEL[p["language"]]
    out["seconds"] = round(time.time() - t0, 2)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:  # no student names: only the message text and the answer
        f.write(json.dumps({"t": time.time(), "msg": msg, **out}, ensure_ascii=False) + "\n")
    return out
