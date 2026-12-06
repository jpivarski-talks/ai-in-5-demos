"""Translate sentences and store every attention tensor (float16) with the piece->word maps, for explore.py.

  python cache_attn.py MODEL out.pkl
Sentences: all of testset3 plus Demo 4.2's examples 1-4 and a few extra regression sentences.
"""
import os, pickle, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attn_lib as L
import testset3

REGRESSION = ["She buys a young horse.", "She buys a fast horse.", "He is in the kitchen.", "I do not eat cheese."]
EXTRA = ["My older sister bought a beautiful blue car yesterday.", "The white car is new.", "He has a red bicycle and a black car.",
         "The old man reads a book.", "The house was not very big.", "I like the kitchen.", "The girl is reading a long letter.",
         "We do not have a dog.", "He has a green bicycle.", "She wants a black dog.", "We see a white house.", "They eat a red apple.",
         "He does not drink milk.", "She is in the garden.", "The small boy has a new ball.", "My father drives a grey truck.",
         "They do not want the soup.", "The cat sleeps on a soft bed.", "I see a beautiful bird.", "She opens the blue door.",
         "She buys a new car.", "She buys a red car."]   # the earlier examples 1 and 2


def main():
    name, out = sys.argv[1], sys.argv[2]
    m = L.Model(name)
    data = []
    sents = [(it["id"], it["en"], it) for it in testset3.items()] + [(f"reg|{k}", s, None) for k, s in enumerate(REGRESSION)] + \
            [(f"extra|{k}", s, None) for k, s in enumerate(EXTRA)]
    for sid, en, it in sents:
        r = m.run(en)
        d = {k: getattr(r, k) for k in ("en", "fr", "fr_text", "src_pieces", "tgt_pieces", "src_ids", "tgt_ids", "en_words", "fr_words", "en_map", "fr_map")}
        for k in ("enc", "dec", "cross"):
            d[k] = [a.astype(np.float16) for a in getattr(r, k)]
        d["id"], d["item"] = sid, it
        data.append(d)
    pickle.dump(data, open(out, "wb"))
    print(len(data), "sentences ->", out)


if __name__ == "__main__":
    main()
