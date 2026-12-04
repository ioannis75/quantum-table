"""Fill the saved-answer file once, so the suggested questions are answered instantly afterwards.

    prewarm.bat                 quick answers for the public question bank (most asked first) and every card's question, in Greek and English (about 190 questions)
    prewarm.bat --no-bank       only the card questions
    prewarm.bat --deep          also the "better answer" (bigger model, much slower)
    prewarm.bat --choices       also the "Και τώρα;" button texts

Needs Ollama running with the model of .env. Safe to stop (Ctrl+C) and run again: it skips what is saved.
On an i5 the quick answers take roughly 10-20 s each: start it before you leave for the night.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def load_env():
    import os
    f = HERE / ".env"
    if f.exists():
        for line in f.read_text("utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def main():
    load_env()
    from professor import answer, cache
    from professor.plan import CARDS, plan
    deep = "--deep" in sys.argv
    qs = []
    for c in CARDS.values():
        qs += [c["question_el"], c["question_en"]]
        if "--choices" in sys.argv:
            for x in c.get("choices") or []:
                qs += [x["el"], x["en"]]
    import json
    bank = HERE / "cards" / "question_bank.json"          # the public question bank: most asked first
    if "--no-bank" not in sys.argv and bank.exists():
        top = []
        for r in json.loads(bank.read_text("utf-8"))["questions"]:
            top += [r["q_el"], r["q_en"]]
        qs = top + qs                                       # asked-most questions are answered first
    qs = list(dict.fromkeys(q for q in qs if q))
    print(f"{len(qs)} questions, saved so far: {cache.size()}")
    t0, made, skipped, failed = time.time(), 0, 0, 0
    for i, q in enumerate(qs, 1):
        p = plan(q)
        if not p["cards"]:
            continue
        for mode in ("quick", "deep") if deep else ("quick",):
            if cache.get(mode, p, q):
                skipped += 1
                continue
            prior = cache.get("quick", p, q) if mode == "deep" else None
            try:
                t1 = time.time()
                text = "".join(answer.stream_explain(p, q, mode=mode, prior=prior))
                cache.put(mode, p, q, text, answer.LAST.get("model"))
                made += 1
                print(f"[{i}/{len(qs)}] {mode} {time.time() - t1:4.0f} s  {q[:60]}")
            except KeyboardInterrupt:
                print("stopped"); return
            except Exception as e:
                failed += 1
                print(f"[{i}/{len(qs)}] {mode} FAILED: {str(e)[:120]}")
                if failed >= 3 and not made:
                    print("The model does not answer. Run check.bat first."); return
    print(f"done: {made} new, {skipped} already saved, {failed} failed, {time.time() - t0:.0f} s. Saved in total: {cache.size()}")


if __name__ == "__main__":
    main()
