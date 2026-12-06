"""One table row per output file: pairs with both twins right, per pattern, and overall.

  python summarize.py out/*_testset3_*.json      (the test set is read from the file name)

A cell is "both right / both twins scorable (dodges)", where dodges counts the pairs lost to a twin with
no gendered pronoun (c'était, cela...). The P column is "both right / all pairs" on the held-out split of
testset3 (dev pairs excluded), the number that criterion P is about.
"""
import collections, importlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def summarize(path):
    setname = re.search(r"_(testset\d?)_", os.path.basename(path)).group(1)
    os.environ["TESTSET"] = setname
    import score
    importlib.reload(score)
    tr = json.load(open(path))
    its = [it for it in score.items() if it["id"] in tr]   # older runs may lack patterns added later
    J = {it["id"]: score.judge(it, tr[it["id"]]) for it in its}
    pairs = collections.defaultdict(dict)
    split = {}
    for it in its:
        k = it["id"].rsplit("|", 1)[0]
        pairs[k][it["ref"]] = J[it["id"]]
        split[k] = it.get("split", "test")
    by = collections.defaultdict(lambda: [0, 0, 0, 0])   # both right, scorable, dodge, total
    P = [0, 0]
    for k, p in pairs.items():
        s = k.split("|")[0]
        st = [p[x]["status"] for x in "AB"]
        ok = all(x == "right" for x in st)
        by[s][3] += 1
        if all(x in ("right", "wrong") for x in st): by[s][1] += 1; by[s][0] += ok
        elif "dodge" in st: by[s][2] += 1
        if split[k] == "test": P[1] += 1; P[0] += ok
    return setname, dict(by), P


if __name__ == "__main__":
    rows = collections.defaultdict(list)
    for f in sys.argv[1:]:
        setname, by, P = summarize(f)
        rows[setname].append((os.path.basename(f), by, P))
    for setname, rs in rows.items():
        schemas = list(dict.fromkeys(k for r in rs for k in r[1]))
        print(f"\n### {setname}\n")
        print("| run | " + " | ".join(schemas) + " | all | " + ("P (held out) |" if setname == "testset3" else ""))
        print("|---" * (len(schemas) + 2 + (setname == "testset3")) + "|")
        for name, by, P in rs:
            tot = [sum(v[i] for v in by.values()) for i in range(4)]
            cells = [(f"{by[s][0]}/{by[s][1]}" + (f" ({by[s][2]})" if by[s][2] else "")) if s in by else "–" for s in schemas]
            print(f"| {name.replace('.json', '')} | " + " | ".join(cells) + f" | {tot[0]}/{tot[3]} |" + (f" {P[0]}/{P[1]} |" if setname == "testset3" else ""))
