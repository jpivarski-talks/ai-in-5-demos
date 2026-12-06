import sys, json, time, ctranslate2, sentencepiece as spm
import os, importlib
items = importlib.import_module(os.environ.get("TESTSET", "testset")).items
d, out = sys.argv[1], sys.argv[2]
sp = spm.SentencePieceProcessor(); sp.load(d + "/sentencepiece.model")
tr = ctranslate2.Translator(d, device="cpu", intra_threads=1)
its = items(); res = {}
try: res = json.load(open(out))
except Exception: pass
t0 = time.time()
for it in its:
    if it["id"] in res: continue
    if time.time() - t0 > 240: break
    src = ["__en__"] + sp.encode(it["en"], out_type=str) + ["</s>"]
    h = tr.translate_batch([src], target_prefix=[["__fr__"]], beam_size=5)[0].hypotheses[0]
    res[it["id"]] = sp.decode(h[1:])
    json.dump(res, open(out, "w"), ensure_ascii=False)
print(len(res), "of", len(its), "done in", round(time.time() - t0), "s")
