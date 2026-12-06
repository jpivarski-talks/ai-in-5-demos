# Third test set: the patterns that matter for choosing Demo 4.2's sentence 5, each with at least
# 12 noun pairs in both gender orders (masculine first, feminine first), so that criterion P
# (>= 90% of twin pairs right) can be measured on a family, not on one sentence.
#
#  pass   "The {A} passed the {B} because it was {fast|slow}."      Jim's original (with "was", no contraction)
#  flee   "The {A} ran away from the {B} because it was {afraid|dangerous}."
#  cross  "The {A} did not cross the {B} because it was too {tired|wide}."   Google's 2017 pair, visible articles
#  close  "The {A} did not cross the {B} because it was {too tired|closed}."  the same, with a cue that only fits the path
#
# Every noun takes "le" or "la" in French (no l', and the second noun is never after "de" + le = "du" in
# the patterns used). "pass" and "flee" use each pair in both orders (A, B) and (B, A), so that word order
# can't decide the pronoun. "cross" can't be reversed (a street does not cross a dog), so it has
# masculine-animal/feminine-path pairs and feminine-animal/masculine-path pairs instead.
#
# SPLIT marks each pair "dev" (may be used to choose a display rule or anything else) or "test" (held out).
from testset2 import N as N2

N = dict(N2)
N.update({
    "zebra": {"zèbre": "m"}, "lioness": {"lionne": "f"}, "panther": {"panthère": "f"}, "owl": {"chouette": "f"},
    "sparrow": {"moineau": "m"}, "pig": {"cochon": "m"}, "duck": {"canard": "m"}, "wasp": {"guêpe": "f"},
    "deer": {"cerf": "m", "chevreuil": "m"}, "lion": {"lion": "m"},
    "shark": {"requin": "m"}, "hawk": {"faucon": "m"}, "viper": {"vipère": "f"},
    "chick": {"poussin": "m"}, "camel": {"chameau": "m"}, 
    "pigeon": {"pigeon": "m"}, "snail": {"escargot": "m"}, "bull": {"taureau": "m"}, "cheetah": {"guépard": "m"},
    "street": {"rue": "f"}, "road": {"route": "f"}, "river": {"rivière": "f"}, "bridge": {"pont": "m"},
    "canal": {"canal": "m"}, "stream": {"ruisseau": "m"}, "ditch": {"fossé": "m"}, "field": {"champ": "m"},
    "valley": {"vallée": "f"}, "square": {"place": "f"}, "lake": {"lac": "m"}, "desert": {"désert": "m"},
    "forest": {"forêt": "f"}, "plain": {"plaine": "f"}, "beach": {"plage": "f"}, "park": {"parc": "m"}, "track": {"piste": "f", "voie": "f"}, "path": {"chemin": "m", "sentier": "m"},
    "snake": {"serpent": "m"}, "cow": {"vache": "f"}, "goat": {"chèvre": "f"}, "giraffe": {"girafe": "f"},
    "gazelle": {"gazelle": "f"}, "frog": {"grenouille": "f"}, "turtle": {"tortue": "f"}, "mouse": {"souris": "f"},
    "hen": {"poule": "f"},
})

both = lambda ps: [p for a, b in ps for p in ((a, b), (b, a))]

# (A, B) pairs; the first 6 of each list are "dev", the rest "test" (each reversal goes with its pair)
PASS = [("rabbit", "turtle"), ("horse", "cow"), ("dog", "turtle"), ("cat", "mouse"), ("fox", "hen"), ("wolf", "goat"),
        ("lion", "giraffe"), ("zebra", "turtle"), ("pig", "gazelle"), ("deer", "frog"), ("tiger", "cow"), ("cheetah", "cow"),
        ("camel", "giraffe"), ("bull", "goat")]
FLEE = [("mouse", "cat"), ("hen", "fox"), ("goat", "wolf"), ("gazelle", "tiger"), ("frog", "snake"), ("zebra", "lioness"),
        ("sparrow", "owl"), ("pig", "panther"), ("deer", "lioness"), ("duck", "wasp"), ("cow", "lion"), ("chick", "owl"),
        ("turtle", "shark"), ("rabbit", "viper")]
# animal (tired) and path (wide): masculine animal + feminine path, then feminine animal + masculine path
CROSS = [("dog", "street"), ("cow", "canal"), ("horse", "road"), ("goat", "stream"), ("wolf", "river"), ("hen", "ditch"),
         ("cat", "street"), ("turtle", "field"), ("fox", "road"), ("mouse", "bridge"), ("rabbit", "river"), ("giraffe", "canal"),
         ("pig", "valley"), ("gazelle", "desert"), ("bull", "forest"), ("frog", "lake"),
         ("monkey", "square"), ("lioness", "desert"), ("zebra", "plain"), ("panther", "stream"), ("lion", "river"), ("cow", "field"),
         ("tiger", "road"), ("goat", "bridge"), ("cheetah", "valley"), ("hen", "garden"), ("deer", "forest"), ("turtle", "path"),
         ("camel", "beach"), ("mouse", "park"), ("duck", "street"), ("giraffe", "lake")]

S = [
    ("pass", "The {A} passed the {B} because it was {w}.", ("fast", "slow"), PASS, True),
    ("flee", "The {A} ran away from the {B} because it was {w}.", ("afraid", "dangerous"), FLEE, True),
    ("cross", "The {A} did not cross the {B} because it was too {w}.", ("tired", "wide"), CROSS, False),
    # "wide" can describe the animal too (it doesn't fit), so this is the pattern used in Demo 4.2: an animal can't be closed
    ("close", "The {A} did not cross the {B} because it was {w}.", ("too tired", "closed"), CROSS, False),
]

def items():
    out = []
    for name, tpl, (wA, wB), pairs, rev in S:
        for k, (a, b) in enumerate(pairs):
            split = "dev" if k < 6 else "test"
            for (x, y) in ([(a, b), (b, a)] if rev else [(a, b)]):
                for w, ref in ((wA, "A"), (wB, "B")):
                    out.append({"id": f"{name}|{x}|{y}|{ref}", "schema": name, "A": x, "B": y, "ref": ref, "split": split,
                                "en": tpl.format(A=x, B=y, w=w)})
    return out

if __name__ == "__main__":
    it = items()
    print(len(it), "sentences,", len(it) // 2, "pairs,", sum(i["split"] == "test" for i in it) // 2, "test pairs")
    for i in it[:4] + [i for i in it if i["schema"] == "cross"][:2]: print(" ", i["id"], "|", i["en"])
    for i in it:
        for n in (i["A"], i["B"]): assert n in N, n
        g = [next(iter(N[n].values())) for n in (i["A"], i["B"])]; assert g[0] != g[1], i["id"]
