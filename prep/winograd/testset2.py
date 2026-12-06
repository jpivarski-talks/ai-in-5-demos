from testset import N as N0
N = dict(N0); N.update({"frog": {"grenouille": "f"}, "snake": {"serpent": "m"}, "goat": {"chèvre": "f"}, "wolf": {"loup": "m"}, "monkey": {"singe": "m"}, "giraffe": {"girafe": "f"},
  "tiger": {"tigre": "m"}, "gazelle": {"gazelle": "f"}, "whale": {"baleine": "f"}, "fish": {"poisson": "m"}, "worm": {"ver": "m"}, "cheese": {"fromage": "m"}})
both = lambda ps: [p for a, b in ps for p in ((a, b), (b, a))]
S = [
 ("flee",   "The {A} ran away from the {B} because it was {w}.", ("afraid", "dangerous"),
            both([("mouse","cat"),("hen","fox"),("rabbit","cow"),("dog","turtle"),("frog","snake"),("goat","wolf"),("monkey","giraffe"),("gazelle","tiger")])),
 ("eat",    "The {A} ate the {B} because it was {w}.", ("hungry", "delicious"),
            [("cat","mouse"),("fox","hen"),("hen","worm"),("whale","fish"),("turtle","fish"),("mouse","cheese"),("wolf","goat"),("snake","frog")]),
 ("follow", "The {A} followed the {B} because it was {w}.", ("lost", "leading the way"),
            both([("dog","cow"),("rabbit","turtle"),("monkey","giraffe")])),
 ("attack", "The {A} attacked the {B} because it was {w}.", ("hungry", "weak"),
            [("wolf","goat"),("tiger","gazelle"),("fox","hen"),("snake","frog"),("whale","fish"),("hen","worm")]),
]
def items():
    out = []
    for name, tpl, (wA, wB), pairs in S:
        for (a, b) in pairs:
            for w, ref in ((wA, "A"), (wB, "B")):
                out.append({"id": f"{name}|{a}|{b}|{ref}", "schema": name, "A": a, "B": b, "ref": ref, "en": tpl.format(A=a, B=b, w=w)})
    return out
