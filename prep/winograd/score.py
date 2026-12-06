import json, re, sys, collections
import os, importlib
_m = importlib.import_module(os.environ.get("TESTSET", "testset")); items, N = _m.items, _m.N
PRON = [(r"\bil\b", "m"), (r"\belle\b", "f"), (r"\bcelui-ci\b", "m"), (r"\bcelle-ci\b", "f"), (r"\bce dernier\b", "m"), (r"\bcette dernière\b", "f")]
def noun_gender(fr, en_noun):
    best = None
    for form, g in N[en_noun].items():
        m = re.search(r"\b" + re.escape(form) + r"s?\b", fr)
        if m and (best is None or m.start() < best[0]): best = (m.start(), g, form)
    return best
def judge(it, fr):
    f = fr.lower().replace("’", "'")
    a, b = noun_gender(f, it["A"]), noun_gender(f, it["B"])
    last = None
    for pat, g in PRON:
        for m in re.finditer(pat, f):
            if last is None or m.start() > last[0]: last = (m.start(), g, m.group(0))
    r = {"pron": last[2] if last else None, "pg": last[1] if last else None, "ga": a[1] if a else None, "gb": b[1] if b else None}
    if not a or not b or a[1] == b[1]: r["status"] = "nouns"       # a noun mistranslated, or both the same gender: can't tell
    elif not last or last[0] < max(a[0], b[0]): r["status"] = "dodge"   # no gendered pronoun after the nouns (c'est, cela, noun repeated...)
    else:
        want = a[1] if it["ref"] == "A" else b[1]
        r["status"] = "right" if last[1] == want else "wrong"
        r["choseA"] = last[1] == a[1]
    return r
def report(name, tr, verbose=False):
    its = items(); J = {it["id"]: judge(it, tr[it["id"]]) for it in its}
    c = collections.Counter(j["status"] for j in J.values())
    scor = [j for j in J.values() if j["status"] in ("right", "wrong")]
    pairs = collections.defaultdict(dict)
    for it in its: pairs[it["id"].rsplit("|", 1)[0]][it["ref"]] = J[it["id"]]
    full = [p for p in pairs.values() if all(p[k]["status"] in ("right", "wrong") for k in "AB")]
    both = sum(1 for p in full if p["A"]["status"] == "right" and p["B"]["status"] == "right")
    same = sum(1 for p in full if p["A"]["pg"] == p["B"]["pg"])
    print(f"\n== {name}: {len(its)} sentences / {len(pairs)} pairs")
    print(f"   sentences: right {c['right']}  wrong {c['wrong']}  no gendered pronoun {c['dodge']}  noun problem {c['nouns']}   → {100*c['right']/max(1,len(scor)):.0f}% right of {len(scor)} scorable")
    print(f"   PAIRS with both twins scorable: {len(full)}; both right: {both} ({100*both/max(1,len(full)):.0f}%); same pronoun for both twins: {same} ({100*same/max(1,len(full)):.0f}%)")
    print(f"   habits: says 'il' {100*sum(j['pg']=='m' for j in scor)/max(1,len(scor)):.0f}%, picks the first noun {100*sum(j['choseA'] for j in scor)/max(1,len(scor)):.0f}%")
    by = collections.defaultdict(lambda: [0, 0])
    for k, p in pairs.items():
        s = k.split("|")[0]
        if all(p[x]["status"] in ("right", "wrong") for x in "AB"): by[s][1] += 1; by[s][0] += (p["A"]["status"] == "right" and p["B"]["status"] == "right")
    print("   pairs both right by schema: " + ", ".join(f"{s} {v[0]}/{v[1]}" for s, v in by.items()))
    if verbose:
        for it in its: print(f"   [{J[it['id']]['status']:5}] {it['en']}  →  {tr[it['id']]}")
    return J
if __name__ == "__main__":
    for f in sys.argv[1:]:
        if f == "-v": continue
        report(f, json.load(open(f)), "-v" in sys.argv)
