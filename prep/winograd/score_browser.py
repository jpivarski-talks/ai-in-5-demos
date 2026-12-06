"""Criteria P, L, R measured on what the browser produced (prep/webllm-test/translation-test.mjs's output).

  python score_browser.py ../translation-test/browser-results.json
"""
import collections, json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TESTSET"] = "testset3"
import score
import testset3
from explore import REG
N = testset3.N


def main():
    res = json.load(open(sys.argv[1]))["results"]
    its = testset3.items()
    # P: score.py's verdicts on the browser's French
    tr = {it["id"]: res[it["en"]]["text"] for it in its}
    J = {it["id"]: score.judge(it, tr[it["id"]]) for it in its}
    pairs = collections.defaultdict(dict)
    for it in its: pairs[(it["schema"], it["A"], it["B"], it["split"])][it["ref"]] = J[it["id"]]["status"]
    print("P (both twins right) by pattern and split:")
    for schema in ("pass", "flee", "cross", "close"):
        for split in ("dev", "test"):
            ps = [v for k, v in pairs.items() if k[0] == schema and k[3] == split]
            print(f"   {schema:5s} {split:4s}: {sum(v['A'] == 'right' and v['B'] == 'right' for v in ps)}/{len(ps)}")
    # L on the cross and close patterns
    for schema, split in [(sc, sp) for sc in ("cross", "close") for sp in ("dev", "test")]:
        ok = n = sw = swn = 0
        tw = collections.defaultdict(dict)
        for it in its:
            if it["schema"] != schema or it["split"] != split: continue
            r = res[it["en"]]
            en, fr = [w.lower() for w in r["en"]], [w.lower() for w in r["fr"]]
            p = [k for k, w in enumerate(fr) if w in ("il", "elle")]
            if not p: continue
            row = r["att"][p[-1]]
            ref, oth = (it["A"], it["B"]) if it["ref"] == "A" else (it["B"], it["A"])
            cr, co = row[en.index(ref)], row[en.index(oth)]
            n += 1; ok += cr >= 0.3 and cr >= 2 * co
            tw[(it["A"], it["B"])][it["ref"]] = row[en.index(it["A"])] > row[en.index(it["B"])]
        for t in tw.values():
            if len(t) == 2: swn += 1; sw += t["A"] and not t["B"]
        print(f"L ({schema}, {split}): pronoun row, referent >= 0.3 and >= 2x the other noun: {ok}/{n}; brighter noun switches between twins: {sw}/{swn}")
    # R
    ex = ["She buys a young horse.", "She buys a fast horse.", "He is in the kitchen.", "I do not eat cheese."]
    for k, s in enumerate(ex):
        r = res[s]; en, fr, M = [w.lower() for w in r["en"]], [w.lower() for w in r["fr"]], np.array(r["att"])
        msg = []
        if k < 2:
            ok = True
            for i, f in enumerate(fr):
                if f in REG[f"reg|{k}"]:
                    j = en.index(REG[f"reg|{k}"][f]); good = M[i].argmax() == j and M[i, j] >= 0.5; ok &= good
                    if not good: msg.append(f"{f}: {en[j]} {M[i, j]:.2f}, largest {en[M[i].argmax()]} {M[i].max():.2f}")
        elif k == 2:
            v = M[fr.index("la"), en.index("kitchen")]; ok = v >= 0.2; msg.append(f"la: kitchen {v:.2f}")
        else:
            ok = all(M[fr.index(w)].argmax() == en.index("not") for w in ("ne", "pas"))
            msg += [f"{w}: not {M[fr.index(w), en.index('not')]:.2f}, largest {en[M[fr.index(w)].argmax()]}" for w in ("ne", "pas")]
        print(f"R example {k + 1}: {'pass' if ok else 'FAIL'}  {r['text']}  " + "; ".join(msg))


if __name__ == "__main__":
    main()
