"""Phase 2, step 5: score candidate drawings (French rows x English columns) against criteria L and R.

  python explore.py cache/tcbig.pkl [--split dev|test|all] [--schema cross]

Every drawing is one fixed rule for all sentences. Word-level matrices, from one sentence's tensors:
  X[l]   cross-attention of decoder layer l, mean over heads: row i = the step that writes French word i
         (its first piece), columns = English words (pieces summed; special tokens dropped, rows renormalized)
  D[l]   decoder self-attention of layer l, mean over heads, from the step that writes French word i to the
         positions holding earlier French words j (key position q holds output piece q-1)
Rules:
  cross(l)                X[l]
  cross(mean)             mean over layers of X[l]
  via(lc, ld, b)          (1-b) X[lc] + b D[ld] X[lc]: "directly, and through the French words already written"
"""
import argparse, collections, itertools, os, pickle, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attn_lib as L
import testset3

N = testset3.N

# Demo 4.2's regression sentences: French word -> its English counterpart (criterion R)
REG = {
    # examples 1 and 2 (until Dec 2026: "She buys a new car." / "She buys a red car.", now in cache_attn.EXTRA)
    "reg|0": {"elle": "she", "achète": "buys", "un": "a", "jeune": "young", "cheval": "horse"},
    "reg|1": {"elle": "she", "achète": "buys", "un": "a", "cheval": "horse", "rapide": "fast"},
}


def words(d):
    return [w[2].lower().replace("’", "'") for w in d["en_words"]], [w[2].lower().replace("’", "'") for w in d["fr_words"]]


def word_mats(d, shift=False):
    """X[l] [nF, nE] (mean over heads), D[l] [H, nF, nF] (per head). With shift, the row of French word i is the
    step whose input is word i's last piece (it writes the next piece), as in "shift-att" alignment."""
    nE, nF = len(d["en_words"]), len(d["fr_words"])
    T = len(d["fr_map"])
    if shift:
        last = [max(t for t, w in enumerate(d["fr_map"]) if w == i) for i in range(nF)]
        rows = [min(k + 1, T - 1) for k in last]
    else:
        rows = [d["fr_map"].index(i) for i in range(nF)]
    rm = [-1] * T
    for i, k in enumerate(rows): rm[k] = i
    X = [L.to_words(a.astype(np.float32).mean(0), rm, d["en_map"], nF, nE)[0] for a in d["cross"]]
    d.setdefault("_Xh", {})[shift] = [[L.to_words(a[h].astype(np.float32), rm, d["en_map"], nF, nE)[0] for h in range(a.shape[0])] for a in d["cross"]]
    Ds = []
    for a in d["dec"]:
        A = a.astype(np.float32)
        Dw = np.zeros((A.shape[0], nF, nF))
        Dself = np.zeros((A.shape[0], nF))
        for i, k in enumerate(rows):
            for q in range(1, k + 1):
                j = d["fr_map"][q - 1]
                if q == k: Dself[:, i] += A[:, k, q]   # the step's own position (its input is the piece just written)
                elif 0 <= j < i: Dw[:, i, j] += A[:, k, q]
                elif j == i: Dself[:, i] += A[:, k, q] # an earlier piece of the same word
        Ds.append((Dw, Dself))
    return X, Ds


def rule_matrix(rule, X, D, Xh=None):
    kind = rule[0]
    if kind == "heads":        # ("heads", aligner heads, coreference heads, b): mean of chosen cross heads, composed
        _, ah, ch, b = rule[:4]
        selfmode = rule[4] if len(rule) > 4 else "with-earlier"
        Xc = np.mean([Xh[l][h] for l, h in ah], 0)
        Dd = np.mean([D[l][0][h] for l, h in ch], 0) if ch else 0 * D[0][0][0]
        if selfmode == "with-earlier":    # own position counted as the word just written (as before)
            Ds = np.mean([D[l][1][h] for l, h in ch], 0) if ch else np.zeros(len(Xc))
            prev = np.zeros_like(Dd)
            for i in range(1, len(Xc)): prev[i, i - 1] = Ds[i]
            M = (1 - b) * Xc + b * (Dd + prev) @ Xc
        elif selfmode == "direct":        # own position counted as direct
            Ds = np.mean([D[l][1][h] for l, h in ch], 0) if ch else np.zeros(len(Xc))
            M = (1 - b) * Xc + b * (Dd @ Xc + Ds[:, None] * Xc)
        else:                             # own position dropped
            M = (1 - b) * Xc + b * Dd @ Xc
        return M / np.maximum(M.sum(1, keepdims=True), 1e-9)
    if kind == "cross":
        M = np.mean(X, 0) if rule[1] == "mean" else X[rule[1]]
    elif kind == "via":
        _, lc, ld, b = rule[:4]
        Xc = np.mean(X, 0) if lc == "mean" else X[lc]
        if isinstance(ld, tuple): Dd = D[ld[0]][0][ld[1]]       # one head (layer, head)
        else: Dd = D[ld][0].mean(0)
        M = (1 - b) * Xc + b * Dd @ Xc
    return M / np.maximum(M.sum(1, keepdims=True), 1e-9)


def evaluate(data, rule, schema="cross", split="dev"):
    Lok, Ln, sw, swn, cells = 0, 0, 0, 0, []
    twins = {}
    Rres = {}
    for d in data:
        it = d["item"]
        en, fr = words(d)
        X, D = d["_mats_s"] if (len(rule) > 4 and rule[4] == "shift") else d["_mats"]
        M = rule_matrix(rule, X, D, d["_Xh"][False])
        if it is not None:
            if it["schema"] != schema or (split != "all" and it["split"] != split): continue
            pr = [k for k, w in enumerate(fr) if w in ("il", "elle")]
            if not pr: continue
            row = M[pr[-1]]
            ref, oth = (it["A"], it["B"]) if it["ref"] == "A" else (it["B"], it["A"])
            if ref not in en or oth not in en: continue
            cr, co = row[en.index(ref)], row[en.index(oth)]
            Ln += 1; Lok += (cr >= 0.3 and cr >= 2 * co); cells.append((cr, co))
            twins.setdefault(it["id"].rsplit("|", 1)[0], {})[it["ref"]] = row[en.index(it["A"])] > row[en.index(it["B"])]
        elif d["id"] in REG:
            ok = True
            for i, f in enumerate(fr):
                if f in REG[d["id"]]:
                    j = en.index(REG[d["id"]][f])
                    ok &= M[i].argmax() == j and M[i, j] >= 0.5
            Rres[d["id"]] = ok
        elif d["id"] == "reg|2":
            Rres[d["id"]] = M[fr.index("la"), en.index("kitchen")] >= 0.2
        elif d["id"] == "reg|3":
            Rres[d["id"]] = all(M[fr.index(w)].argmax() == en.index("not") for w in ("ne", "pas"))
    for k, t in twins.items():
        if len(t) == 2: swn += 1; sw += (t["A"] and not t["B"])
    return {"L": (Lok, Ln), "switch": (sw, swn), "R": Rres, "cells": np.mean(cells, 0) if cells else None}


def fmt(rule, e):
    R = "".join("✓" if e["R"].get(f"reg|{k}") else "✗" for k in range(4))
    c = e["cells"]
    return f"| {rule} | {e['L'][0]}/{e['L'][1]} | {e['switch'][0]}/{e['switch'][1]} | {c[0]:.2f} / {c[1]:.2f} | {R} |"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cache")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--schema", default="cross")
    ap.add_argument("--rules", default="all")
    a = ap.parse_args()
    data = pickle.load(open(a.cache, "rb"))
    for d in data: d["_mats"], d["_mats_s"] = word_mats(d), word_mats(d, shift=True)
    nl = len(data[0]["cross"])
    rules = [("cross", l) for l in range(nl)] + [("cross", "mean")]
    rules += [("cross", l, 0, 0, "shift") for l in range(nl)]
    heads = [(4, 4), (5, 13), (5, 0), (5, 6)]
    rules += [("via", lc, hd, b, sh) for lc in range(2, nl) for hd in heads for b in (0.5, 0.67, 0.8) for sh in ("first", "shift")]
    AL = [(4, 10), (4, 0), (4, 8), (4, 3), (3, 6)]
    CO = [[(4, 4)], [(5, 13)], [(4, 4), (5, 13)]]
    if a.rules == "heads2":
        rules = [("heads", AL[:k], c, b, sm) for k in (1, 2, 4) for c in CO for b in (0.5, 0.67, 0.75, 0.8, 0.9) for sm in ("direct", "drop")]
    elif a.rules == "heads":
        rules = [("heads", AL[:k], [], 0) for k in range(1, 6)]
        rules += [("heads", AL[:k], c, b) for k in range(1, 6) for c in CO for b in (0.5, 0.6, 0.67, 0.75, 0.8)]
    elif a.rules != "all": rules = [eval(r) for r in a.rules.split(";")]
    print(f"{a.cache}: schema {a.schema}, split {a.split}")
    print("| rule | L: referent >= 0.3 and >= 2x other | brighter noun switches | mean cell referent / other | R: examples 1-4 |\n|---|---|---|---|---|")
    res = [(r, evaluate(data, r, a.schema, a.split)) for r in rules]
    for r, e in res:
        print(fmt(r, e))


if __name__ == "__main__":
    main()
