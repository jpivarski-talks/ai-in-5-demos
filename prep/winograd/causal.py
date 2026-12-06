"""Phase 2, step 4: where does the pronoun's gender come from? Independent of any drawing.

For each sentence of a pattern, the model's own translation is teacher-forced, and at the step that
writes the pronoun we measure d = logit(il) - logit(elle). Then we block chosen attention links at
that step only (in every layer) and see whether the choice survives.

  python causal.py MODEL [--schema cross] [--split all|dev|test]
"""
import argparse, collections, os, sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attn_lib as L
import testset3


def find(words, forms):
    forms = {f.lower() for f in forms}
    return [k for k, w in enumerate(words) if w[2].lower().replace("’", "'") in forms]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--schema", default="cross")
    ap.add_argument("--split", default="all")
    ap.add_argument("--order", default="all", help="mf (masculine first noun) or fm, for patterns with fixed roles")
    a = ap.parse_args()
    m = L.Model(a.model)
    L.install_ablation(m.model)
    vocab = m.tok.get_vocab()
    IL = [vocab[p] for p in ("il", "▁il") if p in vocab]
    ELLE = [vocab[p] for p in ("elle", "▁elle") if p in vocab]
    its = [it for it in testset3.items() if it["schema"] == a.schema and (a.split == "all" or it["split"] == a.split)]
    N = testset3.N
    g1 = lambda n: next(iter(N[n].values()))
    if a.order != "all": its = [it for it in its if g1(it["A"]) + g1(it["B"]) == a.order]
    tally = collections.defaultdict(lambda: [0, 0, []])
    att = collections.defaultdict(lambda: [0.0, 0.0, 0, 0])
    for it in its:
        r = m.run(it["en"])
        frw = [w[2].lower().replace("’", "'") for w in r.fr_words]
        pw = [k for k, w in enumerate(frw) if w in ("il", "elle")]
        if not pw: continue
        pw = pw[-1]
        p = r.fr_map.index(pw)                  # first piece of the pronoun = label position p
        enw = [w[2].lower() for w in r.en_words]
        en_nouns = [enw.index(it["A"]), enw.index(it["B"])]
        en_it, cue = enw.index("it"), len(enw) - 2   # the cue word is the last word before "."
        fr_nouns = find(r.fr_words, list(N[it["A"]]) + list(N[it["B"]]))
        if len(fr_nouns) < 2: continue
        fr_arts = [k - 1 for k in fr_nouns]
        enp = lambda ws: [j for j, w in enumerate(r.en_map) if w in ws]
        # decoder input position of label k is k + 1 (the decoder start token is at 0)
        decp = lambda ws: [t + 1 for t, w in enumerate(r.fr_map) if w in ws]
        want = +1 if N[it[it["ref"]]][next(iter(N[it[it["ref"]]]))] == "m" else -1
        tgt = torch.tensor([m.model.config.decoder_start_token_id] + r.tgt_ids)

        def d_now():
            out = m.model(input_ids=torch.tensor(r.src_ids, device="cuda")[None], decoder_input_ids=tgt[None, :-1].cuda())
            lg = out.logits[0, p].float()
            return (lg[IL].max() - lg[ELLE].max()).item()

        Q = [p]
        ref_fr = fr_nouns[0] if it["ref"] == "A" else fr_nouns[1]
        oth_fr = fr_nouns[1] if it["ref"] == "A" else fr_nouns[0]
        for l, D in enumerate(r.dec):
            Dm = D.mean(0)[p]
            a_ref, a_oth = Dm[decp([ref_fr])].sum(), Dm[decp([oth_fr])].sum()
            att[l][0] += a_ref; att[l][1] += a_oth; att[l][2] += a_ref > a_oth; att[l][3] += 1
        tests = {
            "none": [],
            "cross: block both English nouns": [("cross", None, Q, enp(en_nouns))],
            "cross: block English 'it'": [("cross", None, Q, enp([en_it]))],
            "cross: block the cue word": [("cross", None, Q, enp([cue]))],
            "cross: block all English but </s>": [("cross", None, Q, list(range(len(r.src_ids) - 1)))],
            "dec: block French nouns + articles": [("dec", None, Q, decp(fr_nouns + fr_arts))],
            "dec: block all earlier French": [("dec", None, Q, list(range(1, p)))],
            **{f"dec layer {l}: block French nouns + articles": [("dec", [l], Q, decp(fr_nouns + fr_arts))] for l in range(len(m.model.model.decoder.layers))},
            "dec head (5,13) only: block French nouns + articles": [("dec", [5], Q, decp(fr_nouns + fr_arts), [13])],
            "dec head (4,4) only: block French nouns + articles": [("dec", [4], Q, decp(fr_nouns + fr_arts), [4])],
            "dec heads (4,4)+(5,13): block French nouns + articles": [("dec", [4], Q, decp(fr_nouns + fr_arts), [4]), ("dec", [5], Q, decp(fr_nouns + fr_arts), [13])],
            "dec heads (4,4)+(5,13): block the referent noun only": [("dec", [4], Q, decp([ref_fr]), [4]), ("dec", [5], Q, decp([ref_fr]), [13])],
            "dec heads (4,4)+(5,13): block the other noun only": [("dec", [4], Q, decp([oth_fr]), [4]), ("dec", [5], Q, decp([oth_fr]), [13])],
            "both: English nouns + French nouns/articles": [("cross", None, Q, enp(en_nouns)), ("dec", None, Q, decp(fr_nouns + fr_arts))],
        }
        for name, rules in tests.items():
            L.ABLATE[:] = rules
            with torch.no_grad(): d = d_now()
            L.ABLATE[:] = []
            t = tally[name]
            t[0] += (np.sign(d) == want); t[1] += 1; t[2].append(d * want)
    print(f"{a.model}, schema {a.schema}, split {a.split}, order {a.order}: pronoun step, d = logit(il) - logit(elle), signed so + = right")
    print(f"| blocked at the pronoun step (all layers) | right | mean signed d |\n|---|---|---|")
    for name, (ok, n, ds) in tally.items():
        print(f"| {name} | {ok}/{n} | {np.mean(ds):+.2f} |")
    print("\ndecoder self-attention from the pronoun step (mean over heads) to the French noun it refers to vs the other")
    print("| layer | to referent | to other | referent larger |\n|---|---|---|---|")
    for l, (x, y, k, n) in sorted(att.items()):
        print(f"| {l} | {x / n:.3f} | {y / n:.3f} | {k}/{n} |")


if __name__ == "__main__":
    main()

