"""Which cross-attention heads are word aligners? Scored on hand-aligned dev sentences (cache_attn.py's EXTRA,
not Demo 4.2's examples 1-4, which are kept for checking criterion R).

  python align.py cache/tcbig.pkl
"""
import os, pickle, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attn_lib as L

# French word index -> English word index, for cache_attn.EXTRA (content words; punctuation left out)
GOLD = {
    "extra|0": {0: 0, 1: 2, 2: 1, 3: 3, 4: 3, 5: 4, 6: 5, 7: 7, 8: 6, 9: 8},     # Ma sœur aînée a acheté une belle voiture bleue hier
    "extra|1": {0: 0, 1: 2, 2: 1, 3: 3, 4: 4},                                   # La voiture blanche est neuve
    "extra|2": {0: 0, 1: 1, 2: 2, 3: 4, 4: 3, 5: 5, 6: 6, 7: 8, 8: 7},           # Il a un vélo rouge et une voiture noire
    "extra|3": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5},                             # Le vieil homme lit un livre
    "extra|4": {0: 0, 1: 1, 2: 3, 3: 2, 4: 3, 5: 4, 6: 5},                       # La maison n'était pas très grande
    "extra|5": {0: 0, 1: 1, 2: 2, 3: 3},                                         # J'aime la cuisine
    "extra|6": {0: 0, 1: 1, 2: 1, 3: 3, 4: 4, 5: 5, 6: 6},                       # La jeune fille lit une longue lettre
    "extra|7": {0: 0, 1: 2, 2: 3, 3: 2, 5: 5},                                   # Nous n'avons pas de chien
    "extra|8": {0: 0, 1: 1, 2: 2, 3: 4, 4: 3},                                   # Il a un vélo vert
    "extra|9": {0: 0, 1: 1, 2: 2, 3: 4, 4: 3},                                   # Elle veut un chien noir
    "extra|10": {0: 0, 1: 1, 2: 2, 3: 4, 4: 3},                                  # Nous voyons une maison blanche
    "extra|11": {0: 0, 1: 1, 2: 2, 3: 4, 4: 3},                                  # Ils mangent une pomme rouge
    "extra|12": {0: 0, 1: 2, 2: 3, 3: 2, 5: 4},                                  # Il ne boit pas de lait
    "extra|13": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4},                                  # Elle est dans le jardin
    "extra|14": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6},                      # Le petit garçon a une nouvelle balle
    "extra|15": {0: 0, 1: 1, 2: 2, 3: 3, 4: 5, 5: 4},                            # Mon père conduit un camion gris
    "extra|16": {0: 0, 1: 2, 2: 3, 3: 2, 5: 5},                                  # Ils ne veulent pas de soupe
    "extra|17": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 6, 6: 5},                      # Le chat dort sur un lit moelleux
    "extra|18": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4},                                  # Je vois un bel oiseau
    "extra|19": {0: 0, 1: 1, 2: 2, 3: 4, 4: 3},                                  # Elle ouvre la porte bleue
}


def head_word_mats(d, shift):
    nE, nF, T = len(d["en_words"]), len(d["fr_words"]), len(d["fr_map"])
    if shift:
        rows = [min(max(t for t, w in enumerate(d["fr_map"]) if w == i) + 1, T - 1) for i in range(nF)]
    else:
        rows = [d["fr_map"].index(i) for i in range(nF)]
    rm = [-1] * T
    for i, k in enumerate(rows): rm[k] = i
    return [[L.to_words(a[h].astype(np.float32), rm, d["en_map"], nF, nE)[0] for h in range(a.shape[0])] for a in d["cross"]]


def score(M, gold):
    acc = np.mean([M[i].argmax() == j for i, j in gold.items()])
    w = np.mean([M[i, j] for i, j in gold.items()])
    return acc, w


if __name__ == "__main__":
    data = {d["id"]: d for d in pickle.load(open(sys.argv[1], "rb"))}
    for d in GOLD: print(d, [w[2] for w in data[d]["fr_words"]], [w[2] for w in data[d]["en_words"]])
    for shift in (False, True):
        res = {}
        for sid, gold in GOLD.items():
            H = head_word_mats(data[sid], shift)
            for l, hs in enumerate(H):
                for h, M in enumerate(hs):
                    res.setdefault((l, h), []).append(score(M, gold))
        ranked = sorted(((np.mean([a for a, _ in v]), np.mean([w for _, w in v]), k) for k, v in res.items()), reverse=True)
        print(f"\nrows = {'shift' if shift else 'first'}: top heads (argmax accuracy, mean gold weight)")
        for acc, w, (l, h) in ranked[:12]: print(f"  layer {l} head {h:2d}: {acc:.2f} {w:.2f}")
        if shift: continue
        # greedy: add the head that most improves the mean of the chosen heads (argmax accuracy, then gold weight)
        mats = {sid: head_word_mats(data[sid], False) for sid in GOLD}
        def sc(hs):
            v = [score(np.mean([mats[sid][l][h] for l, h in hs], 0), g) for sid, g in GOLD.items()]
            return (round(np.mean([a for a, _ in v]), 3), np.mean([w for _, w in v]))
        chosen, best = [], (0, 0)
        cands = [k for _, _, k in ranked[:16]]
        while True:
            nxt = max(((sc(chosen + [k]), k) for k in cands if k not in chosen), default=None)
            if nxt is None or nxt[0] <= best: break
            best = nxt[0]; chosen.append(nxt[1]); print("  greedy:", chosen, best)
