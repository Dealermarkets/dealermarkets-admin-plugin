"""Compare two extraction passes (or a pass and the merged card) cell by cell.

usage: python diff_cards.py A.json B.json [--out diff.json]

Rate cells are matched on what is printed (page, coverage tier, term, odometer band, class, fuel, deductible), relaxing
the naming-dependent parts step by step, because two passes name programs and coverages differently. Cells matched with
the same cost agree; matched with a different cost differ; the rest are in one copy only. Class rules, surcharges and
exclusions are compared more loosely: read both copies yourself.
"""
import json, re, sys, collections as C

TIERS = ["diamond", "platinum", "gold", "silver", "bronze", "comprehensive", "hightech", "standard", "powertrainplus",
         "powertrain", "leveliv", "leveliii", "levelii", "leveli", "enhanced", "select", "exclusionary", "statedcomponent"]

def n(s): return re.sub(r"[^a-z0-9]+", "", str(s).lower()) if s is not None else ""

def load(p):
    d = json.load(open(p))
    prog = {p["id"]: p for p in d.get("programs", [])}
    cov = {}
    for c in d.get("coverages", []):
        cov.setdefault(c["id"], []).append(c)
    def tier(r):
        cs = cov.get(r.get("coverage"), [])
        c = next((x for x in cs if x.get("program") == r.get("program")), cs[0] if cs else {})
        text = n(r.get("coverage")) + "|" + n(c.get("label")) + "|" + n((prog.get(r.get("program")) or {}).get("label"))
        for t in TIERS:
            if t in text: return t
        return n(c.get("label") or r.get("coverage"))
    def cond(r):
        p = prog.get(r.get("program")) or prog.get((cov.get(r.get("coverage")) or [{}])[0].get("program")) or {}
        return p.get("condition") or n(r.get("program"))
    rows = []
    for r in d.get("rates", []):
        cls = n(r.get("class")).removeprefix("class")
        rows.append(dict(r=r, page=r.get("page"), tier=tier(r), cond=cond(r), tm=r.get("term_months"), tmi=r.get("term_miles"),
                         omin=r.get("odo_min"), omax=r.get("odo_max"), cls=cls, fuel=n(r.get("fuel")) or "", ded=r.get("deductible"),
                         cost=r.get("cost")))
    return d, rows

LEVELS = [
    ("exact", ["page", "cond", "tier", "tm", "tmi", "omin", "omax", "cls", "fuel", "ded"]),
    ("no-ded", ["page", "cond", "tier", "tm", "tmi", "omin", "omax", "cls", "fuel"]),
    ("no-fuel", ["page", "cond", "tier", "tm", "tmi", "omin", "omax", "cls"]),
    ("no-tier", ["page", "tm", "tmi", "omin", "omax", "cls"]),
    ("cost-only", ["page", "tm", "tmi", "omin", "omax"]),  # pairs equal costs only
    ("cost-only-no-odo", ["page", "tm", "tmi", "cls"]),  # pairs equal costs only
]

def diff(A, B):
    ua, ub = list(range(len(A))), list(range(len(B)))
    agree = C.Counter(); differ = []
    for lvl, fields in LEVELS:
        ga, gb = C.defaultdict(list), C.defaultdict(list)
        for i in ua: ga[tuple(A[i][f] for f in fields)].append(i)
        for j in ub: gb[tuple(B[j][f] for f in fields)].append(j)
        ma, mb = set(), set()
        for k in set(ga) & set(gb):
            xa, xb = list(ga[k]), list(gb[k])
            bycost = C.defaultdict(list)
            for j in xb: bycost[B[j]["cost"]].append(j)
            for i in list(xa):
                if bycost[A[i]["cost"]]:
                    j = bycost[A[i]["cost"]].pop(); xa.remove(i); xb.remove(j); ma.add(i); mb.add(j); agree[lvl] += 1
            if not lvl.startswith("cost-only") and len(xa) == 1 and len(xb) == 1:
                differ.append((A[xa[0]], B[xb[0]], lvl)); ma.add(xa[0]); mb.add(xb[0])
        ua = [i for i in ua if i not in ma]; ub = [j for j in ub if j not in mb]
    return agree, differ, [A[i] for i in ua], [B[j] for j in ub]

def lab(x):
    return f"p{x['page']} {x['cond']}/{x['tier']} cls {x['cls']} {x['fuel']} {x['tm']}/{x['tmi']} odo {x['omin']}-{x['omax']} ded {x['ded']}: {x['cost']}"

def rules_key(c): return (c.get("page"), n(c.get("make")), n(c.get("models")), n(c.get("condition")))

if __name__ == "__main__":
    pa, pb = sys.argv[1], sys.argv[2]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    da, A = load(pa); db, B = load(pb)
    agree, differ, oa, ob = diff(A, B)
    print(f"rates A {len(A)} B {len(B)} | agree {sum(agree.values())} {dict(agree)} | differ {len(differ)} | only A {len(oa)} | only B {len(ob)}")
    for a, b, l in differ[:10]: print("  DIFF", l, lab(a), "| B", b["cost"])
    for x in oa[:6]: print("  onlyA", lab(x))
    for x in ob[:6]: print("  onlyB", lab(x))
    # class rules: exact printed key
    ka, kb = C.defaultdict(set), C.defaultdict(set)
    for c in da.get("class_rules", []): ka[rules_key(c)].add(n(c.get("class")))
    for c in db.get("class_rules", []): kb[rules_key(c)].add(n(c.get("class")))
    both = set(ka) & set(kb)
    cd = [k for k in both if ka[k] != kb[k]]
    # class rules by (make, class) multiset, ignoring how rows were split
    mc = lambda d: C.Counter((n(c.get("make")), n(c.get("class"))) for c in d.get("class_rules", []))
    print(f"class rules A {len(ka)} B {len(kb)} | same key {len(both)} (class differs {len(cd)}) | only A {len(set(ka)-set(kb))} only B {len(set(kb)-set(ka))}"
          f" | (make,class) pairs only A {len(set(mc(da))-set(mc(db)))} only B {len(set(mc(db))-set(mc(da)))}")
    for k in cd[:8]: print("  CLASS DIFF", k, ka[k], kb[k])
    sa = C.Counter((s.get("page"), s.get("amount")) for s in da.get("surcharges", []))
    sb = C.Counter((s.get("page"), s.get("amount")) for s in db.get("surcharges", []))
    print(f"surcharges A {sum(sa.values())} B {sum(sb.values())} | same (page,amount) {sum((sa&sb).values())} | only A {sorted((sa-sb).elements())[:12]} | only B {sorted((sb-sa).elements())[:12]}")
    print(f"exclusions A {len(da.get('exclusions',[]))} B {len(db.get('exclusions',[]))} | questions A {len(da.get('questions',[]))} B {len(db.get('questions',[]))} | flags A {da.get('flags')} | B {db.get('flags')}")
    if out:
        json.dump({"agree": dict(agree), "differ": [{"a": a["r"], "b": b["r"], "level": l} for a, b, l in differ],
                   "onlyA": [x["r"] for x in oa], "onlyB": [x["r"] for x in ob],
                   "classDiffer": [{"key": list(k), "a": sorted(ka[k]), "b": sorted(kb[k])} for k in cd],
                   "surOnlyA": [list(x) for x in (sa - sb).elements()], "surOnlyB": [list(x) for x in (sb - sa).elements()]},
                  open(out, "w"), indent=1)
