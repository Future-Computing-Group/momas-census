"""Draw the 20 papers of the author's blind POLICY_SETTERS and PRINCIPALS check: data/pi-validation-policy/draw.json.

Population: the census populations with a census code (policy_check.census_codes: main census and ICLR/AAMAS extension), less
the papers of the earlier author checks (data/pi-validation-50.csv, data/pi-validation/, data/xfam/focus-check-20*.json; their
q ids map to census ids by sample_id) and papers with no abstract. Strata on the census code: 10 papers drawn at random among
those coded POLICY_SETTERS several and 10 among the rest, with random.Random(SEED), then shuffled. The record holds id, title,
abstract and stratum only; the page (validation-ui/build_policy_page.py) shows title and abstract."""
import csv
import glob
import json
import random
import sys
from pathlib import Path

from policy_check import DRAW, ROOT, census_codes

SEED = 20261127
N = 10


def draw(pop, items, excluded=(), seed=SEED, n=N):
    """pop: {id: {"policy_setters": ...}} or {id: (setters, ...)}; items: {id: {"title", "abstract"}}."""
    setters = lambda i: pop[i]["policy_setters"] if isinstance(pop[i], dict) else pop[i][0]
    ok = sorted(i for i in pop if i not in excluded and (items[i].get("abstract") or "").strip())
    rng = random.Random(seed)
    sev = rng.sample([i for i in ok if setters(i) == "several"], n)
    rest = rng.sample([i for i in ok if setters(i) != "several"], n)
    sel = [(i, "setters-several") for i in sev] + [(i, "rest") for i in rest]
    rng.shuffle(sel)
    return [{"id": i, "title": items[i]["title"], "abstract": items[i]["abstract"], "stratum": s} for i, s in sel]


def earlier_checks():
    q = {r["id"] for r in csv.DictReader(open(ROOT / "data/pi-validation-50.csv"))}
    q |= {Path(f).stem for f in glob.glob(str(ROOT / "data/pi-validation/*/*.json"))}
    for f in ("focus-check-20.json", "focus-check-20-draw.json"):
        q |= {x["id"] for x in json.load(open(ROOT / "data/xfam" / f))}
    by_sample = {x["sample_id"]: x["xid"] for x in map(json.loads, open(ROOT / "data/xfam/items-full.jsonl")) if x.get("sample_id")}
    assert q <= set(by_sample), "an earlier-check id has no census id"
    return {by_sample[i] for i in q}


def write(path=DRAW):
    items = {x["xid"]: x for t in ("full", "ext") for x in map(json.loads, open(ROOT / f"data/xfam/items-{t}.jsonl"))}
    rec = draw(census_codes(), items, earlier_checks())
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    return rec


if __name__ == "__main__":
    rec = write(sys.argv[1] if len(sys.argv) > 1 else DRAW)
    print(len(rec), "papers,", sum(r["stratum"] == "setters-several" for r in rec), "from setters several")
