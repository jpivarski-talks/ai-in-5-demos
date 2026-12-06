"""Translate a test set with a Hugging Face model and write {id: french} for score.py.

  python run_hf.py MODEL [--set testset|testset2|testset3] [--beam N] [--dtype float32|float16|bfloat16] [--out out.json]

Families (detected from the model id): Marian/OPUS-MT, T5/Flan-T5 ("translate English to French: "),
NLLB (eng_Latn -> fra_Latn), M2M-100 (en -> fr), MADLAD-400 ("<2fr> "), and causal language models,
which translate from a few-shot prompt ("English: ... / French: ..."), stopping at the end of the line.
The examples 1-4 of Demo 4.2 are translated too and printed, as a regression check.
"""
import argparse, importlib, json, os, sys, time

import torch
from transformers import AutoModelForCausalLM, AutoModelForSeq2SeqLM, AutoTokenizer

REGRESSION = ["She buys a young horse.", "She buys a fast horse.", "He is in the kitchen.", "I do not eat cheese."]

FEW_SHOT = """English: The children are playing in the garden.
French: Les enfants jouent dans le jardin.

English: My mother bought a small table because it was cheap.
French: Ma mère a acheté une petite table parce qu'elle était bon marché.

English: The boy gave the book to his sister because he had finished it.
French: Le garçon a donné le livre à sa sœur parce qu'il l'avait fini.

English: We will not go to the beach tomorrow.
French: Nous n'irons pas à la plage demain.

English: {en}
French:"""


def family(name):
    n = name.lower()
    for key in ("opus-mt", "marian", "nllb", "m2m", "madlad", "t5"):
        if key in n: return key if key != "marian" else "opus-mt"
    return "causal"


def load(name, dtype):
    fam = family(name)
    tok = AutoTokenizer.from_pretrained(name, **({"src_lang": "eng_Latn"} if fam == "nllb" else {"src_lang": "en"} if fam == "m2m" else {}))
    cls = AutoModelForCausalLM if fam == "causal" else AutoModelForSeq2SeqLM
    model = cls.from_pretrained(name, dtype=getattr(torch, dtype)).to("cuda").eval()
    if fam == "causal" and tok.pad_token is None:
        tok.pad_token = tok.eos_token
    if fam == "causal":
        tok.padding_side = "left"
    return fam, tok, model


@torch.no_grad()
def translate(fam, tok, model, sents, beam=1, batch=16):
    out = []
    for i in range(0, len(sents), batch):
        chunk = sents[i:i + batch]
        if fam == "t5": chunk = ["translate English to French: " + s for s in chunk]
        if fam == "madlad": chunk = ["<2fr> " + s for s in chunk]
        if fam == "causal": chunk = [FEW_SHOT.format(en=s) for s in chunk]
        enc = tok(chunk, return_tensors="pt", padding=True).to("cuda")
        kw = dict(num_beams=beam, do_sample=False, max_new_tokens=80, max_length=None)
        if fam == "nllb": kw["forced_bos_token_id"] = tok.convert_tokens_to_ids("fra_Latn")
        if fam == "m2m": kw["forced_bos_token_id"] = tok.get_lang_id("fr")
        if fam == "causal": kw["pad_token_id"] = tok.pad_token_id
        gen = model.generate(**enc, **kw)
        if fam == "causal":
            gen = gen[:, enc["input_ids"].shape[1]:]
        for g in tok.batch_decode(gen, skip_special_tokens=True):
            out.append(g.strip().split("\n")[0].strip() if fam == "causal" else g.strip())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--set", default="testset3")
    ap.add_argument("--beam", type=int, default=1)
    ap.add_argument("--dtype", default="float32")
    ap.add_argument("--out")
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    its = importlib.import_module(a.set).items()
    t0 = time.time()
    fam, tok, model = load(a.model, a.dtype)
    t1 = time.time()
    fr = translate(fam, tok, model, [it["en"] for it in its] + REGRESSION, beam=a.beam)
    t2 = time.time()
    res = {it["id"]: f for it, f in zip(its, fr)}
    out = a.out or f"out/{a.model.split('/')[-1]}_{a.set}_b{a.beam}_{a.dtype}.json"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=0)
    print(f"{a.model} [{fam}] beam {a.beam} {a.dtype}: load {t1 - t0:.0f}s, {len(fr)} sentences in {t2 - t1:.1f}s -> {out}")
    for s, f in zip(REGRESSION, fr[len(its):]): print(f"   {s}  ->  {f}")


if __name__ == "__main__":
    main()
