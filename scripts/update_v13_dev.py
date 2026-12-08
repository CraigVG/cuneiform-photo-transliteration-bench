#!/usr/bin/env python3
"""Render the separate v1.3-dev leaderboard; never alter the v1.2 tables."""
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parents[1];D=ROOT/"v1.3-dev"
START="<!-- V13_DEV:START -->";END="<!-- V13_DEV:END -->"
def pct(x):return f"{100*x:.2f}%"
def pts(x):return f"{100*x:+.2f}"
def ci(x):return f"[{pts(x[0])}, {pts(x[1])}]"
def table_rows(scores):
    rows=[]
    for alias,r in scores["models"].items():
        if "new" not in r:
            o=r["old"]
            rows.append(dict(model=r["model"],route=r["route"],n=0,paired_n=0,
                             old_own=o["own"],old_wrong=o["wrong"],old_gap=o["gap"],
                             old_gap_ci_low=o["gap_ci95"][0],old_gap_ci_high=o["gap_ci95"][1],
                             new_own=None,new_wrong=None,new_gap=None,spent=r["spent"]))
            continue
        o=r["paired_old"];n=r["new"];d=r["paired_change"]
        rows.append(dict(model=r["model"],route=r["route"],n=r["scored"],paired_n=r["paired_n"],
            old_own=o["own"],old_wrong=o["wrong"],old_gap=o["gap"],old_gap_ci_low=o["gap_ci95"][0],old_gap_ci_high=o["gap_ci95"][1],
            new_own=n["own"],new_wrong=n["wrong"],new_gap=n["gap"],new_gap_ci_low=n["gap_ci95"][0],new_gap_ci_high=n["gap_ci95"][1],
            own_change=d["own_change"],own_change_ci_low=d["own_change_ci95"][0],own_change_ci_high=d["own_change_ci95"][1],
            gap_change=d["gap_change"],gap_change_ci_low=d["gap_change_ci95"][0],gap_change_ci_high=d["gap_change_ci95"][1],spent=r["spent"]))
    return sorted(rows,key=lambda r:(r["paired_n"]!=45,-(r["new_gap"] if r["new_gap"] is not None else -1)))
def main():
    scores=json.loads((D/"scores.json").read_text())
    rows=table_rows(scores);fields=list(dict.fromkeys(k for r in rows for k in r))
    with (D/"leaderboard.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fields,lineterminator="\n");writer.writeheader();writer.writerows(rows)
    bymodel={v["model"]:v for v in scores["models"].values()}
    lines=["### v1.3-dev: native-resolution face crops (experimental)",
      "", "**Development only — not a held-out ranking.** Same 45 tablets and scorer 1.3, with native-pixel obverse and reverse crops from the licensed source plate, no repeated plate, and explicitly ordered faces. No test images, predictions, labels, or scores changed.",
      "", "The **reading gap** is signed percentage points of own-tablet aligned sign accuracy minus wrong-tablet accuracy. For each gold tablet we score every other reading of the same catalogue genre, average matched/column counts, and micro-average across target tablets. CIs use 5,000 stratified paired bootstrap draws over target tablets, conditional on the fixed wrong-reading pool. Unlike the v1.2 audit's tier shuffles, this uses exact catalogue genre. Partial cohorts are shown only on their paired subset and are not ranked.",
      "", "| Model (v1.3 route) | Paired n | v1.2 own | v1.2 wrong | v1.2 gap (95% CI) | v1.3 own | v1.3 wrong | v1.3 gap (95% CI) | Δ own (95% CI) | Δ gap (95% CI) | USD |",
      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        m=bymodel[r["model"]]
        name=f'{r["model"]} ({r["route"]})'
        if r["paired_n"]==0:
            lines.append(f"| {name} | 0/45 | {pct(r['old_own'])} | {pct(r['old_wrong'])} | {pts(r['old_gap'])} {ci(m['old']['gap_ci95'])} | — | — | — | — | — | $0.00 |")
        else:
            lines.append(f"| {name} | {r['paired_n']}/45 | {pct(r['old_own'])} | {pct(r['old_wrong'])} | {pts(r['old_gap'])} {ci(m['paired_old']['gap_ci95'])} | {pct(r['new_own'])} | {pct(r['new_wrong'])} | {pts(r['new_gap'])} {ci(m['new']['gap_ci95'])} | {pts(r['own_change'])} {ci(m['paired_change']['own_change_ci95'])} | {pts(r['gap_change'])} {ci(m['paired_change']['gap_change_ci95'])} | ${r['spent']:.3f} |")
    completed=[m for m in scores["models"].values() if m.get("paired_n")==45]
    improved=[m["model"] for m in completed if m["paired_change"]["gap_change_ci95"][0]>0]
    summary=("A positive gap change is supported for "+", ".join(improved)+"." if improved else
             "No completed model shows a clearly positive reading-gap change in this development comparison.")
    lines.extend(["",summary])
    parse_notes=[]
    for m in completed:
        o=m["old_status"].get("parsed",0)+m["old_status"].get("ok",0)
        n=m["status"].get("parsed",0)+m["status"].get("ok",0)
        parse_notes.append(f"{m['model']}: {o}/45 → {n}/45 parsed; {m['finish_reason'].get('length',0)} v1.3 length stops")
    lines.extend(["","Parse coverage (v1.2 → v1.3): "+"; ".join(parse_notes)+"."])
    c=scores["control"]
    lines += ["",f"Existing v1.2 no-reading genre-template control: own **{pct(c['own'])}**, wrong **{pct(c['wrong'])}** (not a comparable reading gap: a wrong target can be the exact gold template copied into another tablet's prediction).",
      "", "The direct Gemini API denied access (403 for the configured Gemini key; 400 for the alternate Google key), so no v1.3 Gemini score is reported. GPT-6.2 Sol used direct OpenAI, original image detail and 4,096 total output tokens instead of OpenRouter's 2,048-token limit; this is a protocol comparison, not an isolated resolution effect. Claude's provider may internally downscale native-pixel crops to its vision limits. OpenRouter charges are returned billing receipts; OpenAI charges are conservative standard-price estimates from returned usage.",
      "", "[Exact image manifest](data/v1.3-dev/inputs.json) · [Score receipts and intervals](v1.3-dev/scores.json) · [CSV](v1.3-dev/leaderboard.csv) · [Reproduce](v1.3-dev/REPRODUCE.md)",""]
    text=(ROOT/"README.md").read_text();block=START+"\n"+"\n".join(lines)+END
    if START in text:
        a,b=text.split(START,1);_,c=b.split(END,1);text=a+block+c
    else:
        text=text.replace("## Data and task",block+"\n\n## Data and task",1)
    (ROOT/"README.md").write_text(text)
if __name__=="__main__":main()
