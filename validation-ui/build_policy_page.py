"""Build Policy-Check.html from template.html: the author codes POLICY_SETTERS and PRINCIPALS (codebook-policy-v2.2.md) blind on
the 20 papers of data/pi-validation-policy/draw.json; after all 20 the page shows where the census codes (policy_check.census_code)
differ and records which reading the author holds. The census codes are embedded base64-encoded and decoded only at that
reveal; the stratum is not embedded. Codes go to the artifact database collections policy-check-validation and
policy-check-adjudication when one is attached, and always to the browser (key policy-check), with a JSON block to copy at the end.
`python3 validation-ui/build_policy_page.py [out.html]`"""
import base64
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from policy_check import DRAW, census_codes  # noqa: E402

out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "Policy-Check.html"
t = (HERE / "template.html").read_text()
rec = json.load(open(DRAW))
cc = census_codes()
data = {"practice": [], "validation": [{"id": r["id"], "title": r["title"], "abstract": r["abstract"]} for r in rec]}
q = lambda s: f"“{s}”" if s else "none"
census = {r["id"]: {"policy_setters": cc[r["id"]][0], "principals": cc[r["id"]][1], "note": f"policy setters {q(cc[r['id']][3])}; principals {q(cc[r['id']][4])}",
                    "note2": "the confirming coder" if cc[r["id"]][2] == "confirming coder" else "the first-stage screen (a screen-negative)"} for r in rec}
blob = base64.b64encode(json.dumps(census, ensure_ascii=False).encode()).decode()

# the codebook text of the two fields, for the full-definition toggle: the general rules, the attack paragraph, both fields and their worked examples
cb = (ROOT / "codebook-policy-v2.2.md").read_text().split("\n")
para = lambda start: next(l for l in cb if l.startswith(start))


def _ex(head):
    out_, k = [], cb.index(head) + 1
    while k < len(cb) and (cb[k].startswith("- ") or not cb[k].strip()):
        if cb[k].startswith("- "):
            out_.append(cb[k][2:])
        k += 1
    return out_


E = html.escape
ul = lambda xs: "<ul>" + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul>"
ex_s, ex_p = _ex("Worked examples for POLICY_SETTERS (invented settings):"), _ex("Worked examples for PRINCIPALS (invented settings):")
full = "".join(f"<p>{E(para(s))}</p>" for s in ("Code each paper", "Attack and defence papers", "POLICY_SETTERS:")) + "<p>Worked examples for POLICY_SETTERS (invented settings):</p>" + ul(ex_s) + f"<p>{E(para('PRINCIPALS:'))}</p><p>Worked examples for PRINCIPALS (invented settings):</p>" + ul(ex_p)

HELP = ('<p>Code from the title and abstract, reading the abstract to its end, for the setting the method or analysis is meant for (its intended use), even when the experiments simulate it; not settings mentioned only in passing. Code what the setting assumes, never what a party could physically do.</p>\n'
        '    <dl class="defs">\n'
        '      <dt>Decision-maker</dt><dd>Any learner, model, agent, player, person or organization that chooses actions in the setting. People the paper only observes, fits with a choice model, uses as data or aggregates as preferences are not decision-makers (data subjects, annotators, users in logs), nor is a population that shifts with the predictions through a distribution map or a feedback loop, nor a natural process called an opponent. An outside attacker (poisoning, adversarial examples, jailbreaks, extraction, privacy attacks) is never a setter or a principal: code the setting it attacks as if it were absent. A participant that breaks the terms of its own exchange for its own gain is a participant. One developer training or running one model is the default: one and one.</dd>\n'
        '      <dt>Policy setters</dt><dd>Who sets the policy of each decision-maker: trains, fine-tunes, prompts or programs it, or chooses which model or agent to deploy, also swapping or retraining it between interactions. One: one party sets every policy (a single learner; a team or population that one developer trains; multi-agent learning in which the authors train, prompt or run every agent, whatever rewards or personas they are given; a simulated market or society whose every agent the designer programs; a protocol or algorithm the paper prescribes for every participant, also a secure-computation protocol among parties that distrust each other). Several: at least two decision-makers have policies set by different parties (agents built, trained or deployed separately by different parties; people or organizations who choose their own actions; participants that choose part of their behaviour for their own objective or bring a model their owner trained outside the method). Decide by who sets each policy, never by roles, names or interests, never by who holds the hardware or the data, and never by who designs the rewards or the rules. Data partition, heterogeneous architectures, distillation, asynchrony or decentralization never make several by themselves, and groupings or client selection that the method computes are prescribed. Formal-model players are coded by the setting\'s assumption: assumed to best respond, maximize their own payoffs or reach an equilibrium for their own payoffs, several (also when the paper computes or learns that equilibrium); all running dynamics the paper prescribes, one (also when modelled as rational). The word "mechanism" alone implies nothing: code what the abstract says the agents do (report, bid, misreport). The owner of an audited or tested model is a separate setter only when the method queries or runs that model. For real parties, behaviour never decides.</dd>\n'
        '      <dt>Principals</dt><dd>How many distinct parties\' interests the decision-makers serve. Count parties, not agents: many agents serving one party are one principal. One: one user, organization or team objective, also agents with separate rewards that one developer designs for its own goal, and ad hoc teamwork or human-AI partners on one shared task reward. Several: at least two parties, aligned or conflicting. A single learner that serves several data holders or user groups with their own interests is several (clinics in a cross-silo federation, clients that each receive a personalized model, fairness across clients, one model aggregating several groups\' preferences, a general assistant whose many users\' data it absorbs). Models that different parties build or deploy serve at least those parties, unless the abstract says they all serve one. Data subjects are not principals because a model is fitted to them (per-person models serve the analyst); people are principals only where the model serves them for their own use. Agents the authors run that stand for distinct real parties (regions, firms) serve those parties (several); agents given opposing roles to test the authors\' own method (a red and a blue team) serve the authors (one).</dd>\n'
        '      <dt>na</dt><dd>The abstract does not fix the answer, or there is no decision-maker.</dd>\n'
        '    </dl>\n'
        f'    <details><summary>Worked examples</summary><p><b>Policy setters</b></p>{ul(ex_s)}<p><b>Principals</b></p>{ul(ex_p)}</details>\n'
        f'    <details><summary>Full definition</summary><div class="full">{full}</div></details>')

CSS = ("details{border-top:1px solid var(--line);padding-top:10px}\nsummary{cursor:pointer;font-weight:600}\n"
       "details ul{margin:6px 0 10px;padding-left:1.2rem;color:var(--muted)}\ndetails li{margin:4px 0}\n.full p{margin:8px 0;color:var(--muted);max-width:none}\n"
       "pre.export{font-family:var(--mono);font-size:.75rem;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px;max-height:16rem;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}\n</style>")

START = ("Twenty accepted papers from NeurIPS, ICML, ICLR, AAMAS and ACM EC, in random order, with no venue or year shown. Pick one option in each of the two rows, then confirm. "
         "The definitions (? or the Definitions button) condense the codebook, with its worked examples and the full text behind Full definition. "
         "Use Unsure whenever you hesitate and pick a reason; the code still counts as given. After all 20, you see where the census codes differ and say which reading you hold; your first codes stay saved as given. "
         "About 30 minutes. Enter confirms, U marks unsure, Backspace goes back one.")

REVEAL = """function censusCodes(){return JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(CENSUS_B64),c=>c.charCodeAt(0))))}
function reveal(){const C=censusCodes();
  for(const it of DATA.validation){if(labels.adjudication[it.id])continue;it.c=C[it.id];const mine=labels.validation[it.id];
    const diffs=FIELDS.filter(f=>it.c[f[0]]!==mine[f[0]]);
    if(diffs.length){$("count").textContent="Differences with the census codes";reconcile(it,diffs);return}}
  finish()}
function exportJSON(){return JSON.stringify(DATA.validation.filter(it=>labels.validation[it.id]).map(it=>Object.assign({id:it.id},labels.validation[it.id],labels.adjudication[it.id]?{adjudication:labels.adjudication[it.id]}:{})),null,1)}
async function undo("""

FINISH = """function finish(){const L=Object.values(labels.validation),c={},p={};for(const r of L){c[r.policy_setters]=(c[r.policy_setters]||0)+1;p[r.principals]=(p[r.principals]||0)+1}
  const u=L.filter(r=>r.unsure).length,nd=Object.keys(labels.adjudication).length;
  $("doneText").textContent="Policy setters: one "+(c.one||0)+", several "+(c.several||0)+", na "+(c.na||0)+". Principals: one "+(p.one||0)+", several "+(p.several||0)+", na "+(p.na||0)+". Marked unsure: "+u+". Papers with a difference recorded: "+nd+". Thank you; the codes are saved.";
  $("export").textContent=exportJSON();show("done");progress()}"""

R = [
    (r"<title>Principal Census Check</title>", "<title>Policy Check</title>"),
    (r"<h1>Principal census check</h1>", "<h1>Policy check</h1>"),
    (r"</style>", CSS),
    (r"<p>Code from the title and abstract only.*?</dl>", HELP),
    (r'const FIELDS = \[.*?\]\]\]\];', 'const FIELDS = [\n  ["policy_setters","Policy setters","who sets each policy",[["one","One"],["several","Several"],["na","Not stated / no decision-maker"]]],\n  ["principals","Principals","whose interests are served",[["one","One"],["several","Several"],["na","Not stated / no decision-maker"]]]];'),
    (r"const DATA = __DATA__;", 'const DATA = __DATA__;\nconst CENSUS_B64 = "__CENSUS__";  // the census codes, decoded only after all 20 papers are coded\nconst PFX = "policy-check-";'),
    (r'phase = "practice", labels = \{practice:\{\}, validation:\{\}\}', 'phase = "validation", labels = {validation:{}, adjudication:{}}'),
    (r'if\(i<0\)\{if\(phase==="practice"\)\{startValidation\(\);return\}finish\(\);return\}', "if(i<0){reveal();return}"),
    (r'"principal-check"', '"policy-check"'),
    (r"db\.collection\(coll\)", "db.collection(PFX+coll)"),
    (r'page:"v1"\}\);', 'page:"policy-v1"});'),
    (r"\n  const diffs=FIELDS\.filter\(f=>it\.c&&.*?if\(diffs\.length\)\{reconcile\(it,diffs\);return\}", ""),
    (r'" · coders: "', '" · census: "'),
    (r"I would change to the coders'", "I would change to the census code"),
    (r'"Coder\'s justification"\+\(it\.c\.conf\?" \("\+it\.c\.conf\+" confidence\)":""\)\+": "', '"Deciding phrases: "'),
    (r'"Second coder: "', '"Census code from "'),
    (r'async function saveRec\(\)\{if\(!rec\)return;rec\.note=\$\("recNote"\)\.value\|\|null;',
     'async function saveRec(){if(!rec)return;rec.note=$("recNote").value||null;labels.adjudication[rec.id]=rec;try{localStorage.setItem("policy-check",JSON.stringify(labels))}catch(e){}'),
    (r'db\.collection\("adjudication"\)', 'db.collection(PFX+"adjudication")'),
    (r"Kept in this view only\.", "Kept in this browser."),
    (r"async function undo\(", REVEAL),
    (r'\$\("startTitle"\)\.textContent="The 51 papers";', '$("startTitle").textContent="The 20 papers";'),
    (r'\$\("startText"\)\.textContent="Fifty-one accepted papers.*?";', lambda: f'$("startText").textContent={json.dumps(START)};'),
    (r"function finish\(\)\{.*?show\(\"done\"\);progress\(\)\}", FINISH),
    (r"<h2>All 50 coded</h2>\s*<p id=\"doneText\"></p>",
     '<h2>All 20 coded</h2>\n    <p id="doneText"></p>\n    <p class="note">Your codes as JSON (one record per paper, with the recorded difference where there is one). If the page says the label store is unavailable, copy this block and send it.</p>\n    <pre class="export" id="export"></pre>\n    <div class="row"><button class="ghost" id="copyBtn">Copy JSON</button></div>'),
    (r'\$\("startTitle"\)\.textContent="Five practice papers first";\s*\$\("startText"\)\.textContent="These are not part.*?";\s*progress\(\);show\("start"\);', "startValidation();"),
    (r'labels=Object\.assign\(\{practice:\{\},validation:\{\}\},s\)', "labels=Object.assign({validation:{},adjudication:{}},s)"),
    (r'for\(const coll of\["practice","validation"\]\)', 'for(const coll of["validation","adjudication"])'),
    (r'if\(n\)\{phase="validation";\$\("skipPractice"\)\.hidden=true;pausedAt=n;\s*if\(n>=DATA\.validation\.length\)\{finish\(\);return\}',
     'if(n){pausedAt=n;\n      if(n>=DATA.validation.length){next();return}'),
    (r'\$\("resume"\)\.onclick=', '$("copyBtn").onclick=()=>{try{navigator.clipboard.writeText($("export").textContent);setStatus("JSON copied")}catch(e){setStatus("Select the block and copy it by hand",true)}};\n$("resume").onclick='),
]
for a, b in R:
    t, n = re.subn(a, (lambda _m, b=b: b()) if callable(b) else (lambda _m, b=b: b), t, flags=re.S)
    assert n >= 1, a[:60]
t = t.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__CENSUS__", blob)
out.write_text(t)
print(out, len(data["validation"]))
