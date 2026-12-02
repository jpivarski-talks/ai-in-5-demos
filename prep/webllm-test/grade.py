"""Grade the saved completions: for each test, right or wrong at temperature 0, and how many of the
temperature-0.5 samples were right. For "verbatim", the number of words of Alice reproduced exactly
at temperature 0, and how many samples got at least 30.

    python3 grade.py [RESULTS_DIR ...]        (default: results)   -v also prints the completions
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "prompts.json")))
TESTS = {t["id"]: t for t in P["tests"]}


def words(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", "'").replace("”", "'").replace('"', "'").replace("_", "").replace("--", "—")
    return re.findall(r"[\w']+|[^\w\s]", s.lower())


ALICE = words(P["alice"])


def verbatim_words(prompt, completion):
    n = 0
    for a, b in zip(words(prompt + completion), ALICE):
        if a != b:
            break
        n += 1
    return max(0, n - len(words(prompt)))


def right(t, text):
    if t["grade"] == "verbatim":
        return verbatim_words(t["prompt"], text) >= 30
    return re.search(t["grade"], text.strip(), re.I) is not None


def main():
    verbose = "-v" in sys.argv
    dirs = [a for a in sys.argv[1:] if a != "-v"] or [os.path.join(HERE, "results")]
    data = {}
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            r = json.load(open(f))
            if all(x["id"] in TESTS for x in r["results"]):
                # name each column by its folder too, so that results-mac/X and results-linux/X don't collide
                name = os.path.basename(f)[:-5]
                data[f"{os.path.basename(os.path.normpath(d))}/{name}" if len(dirs) > 1 else name] = r
    names = list(data)
    print("| test | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(names))
    for tid, t in TESTS.items():
        row = [tid]
        for n in names:
            r = next((x for x in data[n]["results"] if x["id"] == tid), None)
            if r is None:
                row.append("–")
                continue
            runs = r["runs"]
            if t["grade"] == "verbatim":
                vs = [verbatim_words(t["prompt"], x["text"]) for x in runs[1:]]
                row.append(f"{verbatim_words(t['prompt'], runs[0]['text'])} words, {sum(v >= 30 for v in vs)}/{len(vs)}")
            else:
                row.append(("✓" if right(t, runs[0]["text"]) else "✗") + f" {sum(right(t, x['text']) for x in runs[1:])}/{len(runs) - 1}")
        print("| " + " | ".join(row) + " |")
    for n in names:
        dec = [x["usage"]["extra"]["decode_tokens_per_s"] for r in data[n]["results"] for x in r["runs"][1:]
               if (x.get("usage") or {}).get("extra", {}).get("decode_tokens_per_s") and x["usage"]["completion_tokens"] >= 8]
        dec = dec or [x["usage"]["extra"]["decode_tokens_per_s"] for r in data[n]["results"] for x in r["runs"]
                      if (x.get("usage") or {}).get("extra", {}).get("decode_tokens_per_s")]   # K = 0: temperature 0 only
        dec.sort()
        speed = f"{dec[len(dec) // 2]:.1f}" if dec else "?"
        print(f"\n{n}: median output speed {speed} tokens/s; load {data[n]['loadSeconds']:.1f} s "
              f"({'from cache' if data[n].get('cachedBefore') else 'download'}); GPU {data[n].get('gpu')}")
        if verbose:
            for r in data[n]["results"]:
                print(f"- {r['id']}: {r['runs'][0]['text'].strip()[:150]!r}")


if __name__ == "__main__":
    main()
