"""The author's blind check of POLICY_SETTERS and PRINCIPALS on 20 papers: census codes, draw, page and fragments."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
DATA = os.path.exists("data/xfam/policy-v2/results-parsed.jsonl") and os.path.exists("data/xfam/items-full.jsonl")


def test_census_code_is_the_confirmer_in_the_parts_else_the_screen():
    from policy_check import census_code
    screen = {"a": {"policy_setters": "one", "principals": "one"}, "b": {"policy_setters": "one", "principals": "na"}}
    claude = {"a": {"policy_setters": "several", "principals": "several", "policy_quote": "q"}, "b": {"policy_setters": "several", "principals": "one"}}
    assert census_code("a", {"a": "n"}, claude, screen)[:3] == ("several", "several", "confirming coder")
    assert census_code("b", {"a": "n"}, claude, screen)[:3] == ("one", "na", "screen")  # a confirmer code outside the parts never enters


def _pop(n=60):
    pop = {f"x{k:03d}": {"policy_setters": "several" if k % 4 == 0 else ("na" if k % 7 == 0 else "one"), "principals": "one"} for k in range(n)}
    items = {i: {"xid": i, "title": f"T {i}", "abstract": f"A {i}"} for i in pop}
    return pop, items


def test_draw_is_ten_and_ten_seeded_shuffled_and_excludes_earlier_checks():
    from draw_policy_check import draw
    pop, items = _pop()
    out = draw(pop, items, excluded={"x000", "x001"}, seed=7)
    assert len(out) == 20 and len({r["id"] for r in out}) == 20
    assert sum(r["stratum"] == "setters-several" for r in out) == 10 and sum(r["stratum"] == "rest" for r in out) == 10
    assert all((pop[r["id"]]["policy_setters"] == "several") == (r["stratum"] == "setters-several") for r in out)
    assert not {"x000", "x001"} & {r["id"] for r in out}
    assert out == draw(pop, items, excluded={"x000", "x001"}, seed=7)
    assert [r["stratum"] for r in out] != sorted(r["stratum"] for r in out)  # shuffled, not in stratum blocks
    assert set(out[0]) == {"id", "title", "abstract", "stratum"}


@pytest.mark.skipif(not DATA, reason="needs the census files")
def test_draw_script_reproduces_the_record(tmp_path):
    import draw_policy_check
    draw_policy_check.write(tmp_path / "draw.json")
    assert (tmp_path / "draw.json").read_bytes() == (ROOT / "data/pi-validation-policy/draw.json").read_bytes()


def test_record_carries_no_codes():
    rec = json.load(open(ROOT / "data/pi-validation-policy/draw.json"))
    assert len(rec) == 20 and all(set(r) == {"id", "title", "abstract", "stratum"} for r in rec)
    assert sum(r["stratum"] == "setters-several" for r in rec) == 10


def _author(tmp, codes, as_list=False):
    d = tmp / "validation"
    d.mkdir()
    recs = [{"policy_setters": s, "principals": p, "unsure": u, "why": None, "ms": 1000, "pos": k, "page": "policy-v1"} for k, (s, p, u) in enumerate(codes)]
    if as_list:
        (d / "export.json").write_text(json.dumps([{"id": f"x{k:03d}", **r} for k, r in enumerate(recs)]))
    else:
        for k, r in enumerate(recs):
            (d / f"x{k:03d}.json").write_text(json.dumps(r))
    return d


def _fixture():
    # census: setters 10 several, 10 one; principals 12 several, 8 one
    census = {f"x{k:03d}": ("several" if k < 10 else "one", "several" if k < 12 else "one") for k in range(20)}
    # author: setters differs on x000, x001, x019 (x019 marked unsure, still counts); principals differs on x011
    author = [("one" if k in (0, 1) else ("several" if k == 19 else census[f"x{k:03d}"][0]), "one" if k == 11 else census[f"x{k:03d}"][1], k == 19) for k in range(20)]
    return census, author


@pytest.mark.parametrize("as_list", [False, True])
def test_fragments_on_a_fixture(tmp_path, as_list):
    from census import kappa
    from policy_check import fragments, load_author
    census, author = _fixture()
    a = load_author(_author(tmp_path, author, as_list))
    assert len(a) == 20 and a["x019"]["unsure"] is True
    f = fragments(a, census)
    ks = kappa([x[0] for x in author], [census[f"x{k:03d}"][0] for k in range(20)])
    kp = kappa([x[1] for x in author], [census[f"x{k:03d}"][1] for k in range(20)])
    assert f["policy-check-n.tex"] == "20"
    assert f["policy-check-setters.tex"] == f"17 of 20 ($\\kappa = {ks:.2f}$)"
    assert f["policy-check-principals.tex"] == f"19 of 20 ($\\kappa = {kp:.2f}$)"
    assert f["policy-check-kappa-short.tex"] == f"$\\kappa = {ks:.2f}$ on POLICY\\_SETTERS and $\\kappa = {kp:.2f}$ on PRINCIPALS"


def test_blind_code_is_the_adjudication_mine_and_undefined_kappa_prints_a_dash(tmp_path):
    from policy_check import fragments, load_author
    census = {f"x{k:03d}": ("one", "one") for k in range(20)}
    d = _author(tmp_path, [("one", "one", False)] * 20)
    (d / "x000.json").write_text(json.dumps({"policy_setters": "several", "principals": "one", "unsure": False}))  # re-saved after the reveal
    adj = tmp_path / "adjudication"
    adj.mkdir()
    (adj / "x000.json").write_text(json.dumps({"id": "x000", "fields": {"policy_setters": {"mine": "one", "coders": "one", "verdict": "mine"}}}))
    f = fragments(load_author(d), census)
    assert f["policy-check-setters.tex"] == "20 of 20 ($\\kappa$ undefined, one code throughout)"


def test_write_skips_without_author_files(tmp_path):
    from policy_check import write
    assert write(tmp_path / "si", tmp_path / "none") == {}
    assert not (tmp_path / "si").exists() or not list((tmp_path / "si").iterdir())


@pytest.mark.skipif(not DATA, reason="needs the census files")
def test_page_is_blind_until_the_reveal(tmp_path):
    out = tmp_path / "Policy-Check.html"
    r = subprocess.run([sys.executable, str(ROOT / "validation-ui/build_policy_page.py"), str(out)], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    html = out.read_text()
    assert "<title>Policy Check</title>" in html and "About 30 minutes" in html
    assert '"policy-check-"' in html and 'db.collection(PFX+coll)' in html and 'db.collection(PFX+"adjudication")' in html
    data = json.loads(re.search(r"const DATA = (.*?);\n", html).group(1))
    rec = json.load(open(ROOT / "data/pi-validation-policy/draw.json"))
    assert data["practice"] == [] and [x["id"] for x in data["validation"]] == [r["id"] for r in rec]
    assert all(set(x) == {"id", "title", "abstract"} for x in data["validation"])  # no codes, no stratum
    assert "setters-several" not in html and "confirming coder" not in html  # census codes only in the encoded blob
    assert "Full definition" in html and "Count parties, not agents" in html
    assert html == (ROOT / "validation-ui/Policy-Check.html").read_text()  # the committed page is the built one


def test_reconciliation_fragment_counts_verdicts_for_the_census_code(tmp_path):
    from policy_check import reconciliation
    adj = tmp_path / "adjudication"
    adj.mkdir()
    (adj / "a.json").write_text(json.dumps({"id": "a", "fields": {"policy_setters": {"mine": "one", "coders": "several", "verdict": "coders"}, "principals": {"mine": "one", "coders": "several", "verdict": "mine"}}}))
    (adj / "b.json").write_text(json.dumps({"id": "b", "fields": {"policy_setters": {"mine": "one", "coders": "several", "verdict": "unclear"}}}))
    assert reconciliation(adj) == "1 of 3"


def test_formal_fragment_counts_setters_disagreements_on_formal_model_parties():
    from policy_check import formal_share
    author = {"a": {"policy_setters": "one"}, "b": {"policy_setters": "one"}, "c": {"policy_setters": "several"}, "d": {"policy_setters": "one"}}
    census = {"a": ("several", "x"), "b": ("several", "x"), "c": ("one", "x"), "d": ("one", "x")}
    parties = {"a": "formal-model", "b": "humans"}
    assert formal_share(author, census, parties) == "1 of 3"
