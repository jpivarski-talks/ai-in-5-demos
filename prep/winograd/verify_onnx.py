"""Check the ONNX export against Hugging Face, and re-measure criteria P, L, R on what the browser will run.

  python verify_onnx.py ONNXDIR [int8|fp32]

1. Hugging Face greedy translations vs the ONNX graphs' greedy translations (all of testset3 + regressions).
2. The ONNX graphs' attention vs Hugging Face's (teacher-forced on the same tokens), max abs difference.
3. P (score.py), L and R (explore.py's rule) computed from the ONNX outputs.
Writes ONNXDIR/translations_<variant>.json and ONNXDIR/reference_<variant>.json (for the JS parity test).
"""
import json, os, sys

import numpy as np
import onnxruntime as ort
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attn_lib as L
import explore
import testset3
from cache_attn import EXTRA, REGRESSION
from export_onnx import NAME, greedy

RULE = ("heads", [(4, 10), (4, 8), (4, 0)], [(5, 13)], 0.75, "direct")


def main():
    d, variant = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "int8")
    sfx = "_int8" if variant == "int8" else ""
    so = ort.SessionOptions(); so.intra_op_num_threads = 1
    E = ort.InferenceSession(f"{d}/encoder{sfx}.onnx", so, providers=["CPUExecutionProvider"])
    D = ort.InferenceSession(f"{d}/decoder{sfx}.onnx", so, providers=["CPUExecutionProvider"])
    enc_fn = lambda ids: E.run(None, {"input_ids": np.array([ids], np.int64)})
    dec_fn = lambda tok, t, pk, pv, ck, cv: D.run(None, {
        "token": np.array([tok], np.int64), "position": np.array([t], np.int64), "past_k": pk, "past_v": pv, "cross_k": ck, "cross_v": cv})
    hf = L.Model(NAME, device="cpu")
    tok = hf.tok
    cfg = hf.model.config
    sents = [(it["id"], it["en"], it) for it in testset3.items()] + [(f"reg|{k}", s, None) for k, s in enumerate(REGRESSION)] + \
            [(f"extra|{k}", s, None) for k, s in enumerate(EXTRA)]
    same, maxdiff, data, trans, ref = 0, 0.0, [], {}, {}
    import time
    times = []
    for sid, en, it in sents:
        src = tok(en)["input_ids"]
        t0 = time.time()
        out, catts, satts = greedy(enc_fn, dec_fn, src, cfg.decoder_start_token_id, cfg.eos_token_id, cfg.pad_token_id)
        times.append(time.time() - t0)
        r = hf.run(en, fr_ids=torch.tensor([cfg.decoder_start_token_id] + out))      # teacher-forced on the ONNX tokens
        _, g = hf.translate_ids(en)                                                    # Hugging Face's own greedy output
        same += (g[1:].tolist() == out)
        T = len(out)
        cross = [np.stack([c[l] for c in catts], 1) for l in range(cfg.decoder_layers)]          # [H, T, S]
        dec = []
        for l in range(cfg.decoder_layers):
            A = np.zeros((cfg.decoder_attention_heads, T, T), np.float32)
            for t, s in enumerate(satts): A[:, t, :t + 1] = s[l]
            dec.append(A)
        maxdiff = max(maxdiff, max(np.abs(cross[l] - r.cross[l]).max() for l in range(len(cross))), max(np.abs(dec[l] - r.dec[l]).max() for l in range(len(dec))))
        rec = {k: getattr(r, k) for k in ("en", "fr", "fr_text", "src_pieces", "tgt_pieces", "src_ids", "tgt_ids", "en_words", "fr_words", "en_map", "fr_map")}
        rec.update(id=sid, item=it, cross=cross, dec=dec)
        data.append(rec)
        if it: trans[sid] = r.fr
        if True:
            X, Dm = explore.word_mats(rec)
            M = explore.rule_matrix(RULE, X, Dm, rec["_Xh"][False])
            ref[en] = {"id": sid, "src_ids": src, "tgt_ids": out, "fr": r.fr, "en_words": [w[2] for w in r.en_words], "fr_words": [w[2] for w in r.fr_words],
                       "att": np.round(M, 5).tolist()}
    print(f"{variant}: greedy translations identical to Hugging Face: {same}/{len(sents)}; max |attention difference| (vs HF on the same tokens): {maxdiff:.4f}")
    print(f"   time per sentence (1 CPU thread, onnxruntime native): median {np.median(times):.2f}s, max {np.max(times):.2f}s")
    json.dump(trans, open(f"{d}/translations_{variant}.json", "w"), ensure_ascii=False, indent=0)
    json.dump(ref, open(f"{d}/reference_{variant}.json", "w"), ensure_ascii=False)
    for x in data: x["_mats"] = explore.word_mats(x)
    for sp in ("dev", "test"):
        e = explore.evaluate(data, RULE, "cross", sp)
        print(f"   L ({sp}): {e['L'][0]}/{e['L'][1]}, twins switch {e['switch'][0]}/{e['switch'][1]}, mean cells {e['cells'].round(2)}; R {dict((k, bool(v)) for k, v in e['R'].items())}")


if __name__ == "__main__":
    main()
