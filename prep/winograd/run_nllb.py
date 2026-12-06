import sys, json, time, numpy as np, onnxruntime as ort, sentencepiece as spm
import os, importlib
items = importlib.import_module(os.environ.get("TESTSET", "testset")).items
D = "/home/claude/mt/nllb/"
so = ort.SessionOptions(); so.intra_op_num_threads = 1
S = {k: ort.InferenceSession(D + f"NLLB_{k}.onnx", so, providers=["CPUExecutionProvider"]) for k in ["encoder", "cache_initializer", "decoder", "embed_and_lm_head"]}
sp = spm.SentencePieceProcessor(); sp.load(D + "spm.model")
ENG, FRA, EOS = 256047, 256057, 2
Z = np.zeros((1, 1, 1024), np.float32)
def embed(ids): return S["embed_and_lm_head"].run(["embed_matrix"], {"use_lm_head": np.array([False]), "input_ids": ids, "pre_logits": Z})[0]
def translate(text, max_len=60):
    ids = np.array([[ENG] + [i + 1 for i in sp.encode(text)] + [EOS]], np.int64); mask = np.ones_like(ids)
    enc = S["encoder"].run(None, {"input_ids": ids, "attention_mask": mask, "embed_matrix": embed(ids)})[0]
    names = [o.name for o in S["cache_initializer"].get_outputs()]
    cache = dict(zip(names, S["cache_initializer"].run(None, {"encoder_hidden_states": enc})))
    past = {f"past_key_values.{i}.decoder.{kv}": np.zeros((1, 16, 0, 64), np.float32) for i in range(12) for kv in ("key", "value")}
    onames = [o.name for o in S["decoder"].get_outputs()]
    tok, out = EOS, []
    for step in range(max_len):
        x = np.array([[tok]], np.int64)
        feed = {"input_ids": x, "embed_matrix": embed(x), "encoder_attention_mask": mask, **past}
        for i in range(12):
            for kv in ("key", "value"): feed[f"past_key_values.{i}.encoder.{kv}"] = cache[f"present.{i}.encoder.{kv}"]
        r = dict(zip(onames, S["decoder"].run(None, feed)))
        for i in range(12):
            for kv in ("key", "value"): past[f"past_key_values.{i}.decoder.{kv}"] = r[f"present.{i}.decoder.{kv}"]
        if step == 0: tok = FRA; continue          # the first output slot is the forced target-language tag
        logits = S["embed_and_lm_head"].run(["logits"], {"use_lm_head": np.array([True]), "input_ids": np.zeros((1, 1), np.int64), "pre_logits": r["pre_logits"]})[0]
        tok = int(logits[0, 0].argmax())
        if tok == EOS: break
        out.append(tok)
    return sp.decode([t - 1 for t in out if t < 256001])
if __name__ == "__main__":
    out = sys.argv[1]; res = {}
    try: res = json.load(open(out))
    except Exception: pass
    t0 = time.time(); print("check:", translate("The trophy does not fit in the suitcase because it is too big."), round(time.time() - t0, 1), "s", flush=True)
    for it in items():
        if it["id"] in res: continue
        if time.time() - t0 > 225: break
        res[it["id"]] = translate(it["en"]); json.dump(res, open(out, "w"), ensure_ascii=False)
    print(len(res), "of", len(items()), "done")
