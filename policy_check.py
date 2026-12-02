"""The author's blind check of POLICY_SETTERS and PRINCIPALS (codebook-policy-v2.2.md) on the 20 papers of
data/pi-validation-policy/draw.json (draw_policy_check.py), against the codes behind the census figures.

Census code of a paper (census_code): the estimates (twostage.table on load_policy2) use the confirming coder's v2 code
(data/coded/policy2-add-*.jsonl, joined by twostage.join_policy) for every paper in the v2 stage-2 parts (twostage.policy2_parts:
the confirmed parts and the random slices of screen-negatives), and the v2 screen's code (data/xfam/policy-v2/results-parsed.jsonl)
for every other paper, which enters the figures as a screen-negative. The population is the census populations of the main
census and the ICLR/AAMAS extension (twostage.POPS and POPS_EXT; the AAMAS EA sensitivity population is left out).

Author codes: data/pi-validation-policy/validation/*.json, one file per paper as the page (validation-ui/Policy-Check.html)
saves it (file stem = paper id), or files holding an exported JSON list of records with an "id". The blind code is the
adjudication record's "mine" (data/pi-validation-policy/adjudication/*.json) where one exists, else the validation record;
Unsure codes count as given. `python3 policy_check.py [si dir]` writes si/policy-check-{n,setters,principals,kappa-short}.tex,
and only when the author's codes exist (si_tables.py calls write)."""
import json
import sys
from pathlib import Path

from census import kappa

ROOT = Path(__file__).resolve().parent
AUTHOR = ROOT / "data/pi-validation-policy/validation"
DRAW = ROOT / "data/pi-validation-policy/draw.json"
FIELDS = ("policy_setters", "principals")


def census_code(i, part, claude, screen):
    """(setters, principals, source, policy quote, principals quote) of paper i as the census figures use it."""
    r, src = (claude[i], "confirming coder") if i in part else (screen[i], "screen")
    return r["policy_setters"], r["principals"], src, r.get("policy_quote", ""), r.get("principals_quote", "")


def census_codes():
    """Census code of every paper in the census populations, by id."""
    import os
    from twostage import POPS, POPS_EXT, load_policy2
    cwd = os.getcwd()
    os.chdir(ROOT)  # twostage reads relative paths
    try:
        out = {}
        for tag, pops in (("full", POPS), ("ext", POPS_EXT)):
            items, screen, part, claude = load_policy2(tag)
            for i, x in items.items():
                if any(keep(x, screen[i]) for keep in pops.values()):
                    out[i] = census_code(i, part, claude, screen)
        return out
    finally:
        os.chdir(cwd)


def load_author(d=AUTHOR):
    d = Path(d)
    out = {}
    for f in sorted(d.glob("*.json")):
        v = json.load(open(f))
        for r in (v if isinstance(v, list) else [{"id": f.stem, **v}]):
            out[r["id"]] = r
    for f in sorted((d.parent / "adjudication").glob("*.json")):
        a = json.load(open(f))
        for k, v in a["fields"].items():
            out[a["id"]] = {**out[a["id"]], k: v["mine"]}
    return out


def _cell(a, b):
    k = kappa(a, b)
    kap = f"$\\kappa = {k:.2f}$" if k is not None else "$\\kappa$ undefined, one code throughout"
    return f"{sum(x == y for x, y in zip(a, b))} of {len(a)} ({kap})", kap


def fragments(author, census):
    ids = sorted(author)
    cells = {f: _cell([author[i][f] for i in ids], [census[i][n] for i in ids]) for n, f in enumerate(FIELDS)}
    return {"policy-check-n.tex": f"{len(ids)}",
            "policy-check-setters.tex": cells["policy_setters"][0],
            "policy-check-principals.tex": cells["principals"][0],
            "policy-check-kappa-short.tex": f"{cells['policy_setters'][1]} on POLICY\\_SETTERS and {cells['principals'][1]} on PRINCIPALS"}


def reconciliation(adj=AUTHOR.parent / "adjudication"):
    """'k of n': differing field codes on which the author, after the reveal, adopted the census code."""
    v = [f["verdict"] for p in sorted(Path(adj).glob("*.json")) for f in json.load(open(p))["fields"].values()]
    return f"{sum(x == 'coders' for x in v)} of {len(v)}"


def formal_share(author, census, parties):
    """'k of n': POLICY_SETTERS disagreements whose paper the parties code assigns to formal-model players."""
    dis = [i for i in sorted(author) if author[i]["policy_setters"] != census[i][0]]
    return f"{sum(parties.get(i) == 'formal-model' for i in dis)} of {len(dis)}"


def load_parties():
    """First coder's parties code by id over the parties passes (no second-coder files); the policy2 pass wins."""
    import os
    from round2 import load_parties as lp
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        out = {}
        for pat in ("r2-parties-0*", "r2-parties-ext-0*", "r2-parties-policy-0*", "r2-parties-policy2-0*"):  # first codes, later passes win
            out.update(lp(f"data/coded/{pat}.jsonl"))
        return out
    finally:
        os.chdir(cwd)


def write(out="si", d=AUTHOR):
    """Write the fragments into out if the author's codes exist; returns {name: text} (empty when they do not)."""
    if not list(Path(d).glob("*.json")):
        return {}
    author = load_author(d)
    drawn = [r["id"] for r in json.load(open(DRAW))]
    assert sorted(author) == sorted(drawn), "author codes and the draw differ"
    c = census_codes()
    f = fragments(author, {i: c[i] for i in drawn})
    f["policy-check-adopted.tex"] = reconciliation(Path(d).parent / "adjudication")
    f["policy-check-formal.tex"] = formal_share(author, c, load_parties())
    Path(out).mkdir(parents=True, exist_ok=True)
    for name, text in f.items():
        (Path(out) / name).write_text(text)
    return f


if __name__ == "__main__":
    print(write(sys.argv[1] if len(sys.argv) > 1 else "si") or "no author codes yet")
