#!/usr/bin/env python3
"""Regenerate tables from scored complete cohorts; never rank incomplete cohorts."""
import csv
import json
from pathlib import Path
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["Model","Provider","Release/catalog date¹","Run date (UTC)","Sign accuracy ↑",
           "Line SER ↓","Mean line SER ↓","Numeral accuracy ↑","Abst. P/R","Searchable lines ↑",
           "Ur III ↑","OB ↑","Damaged ↑","USD/tablet","s/tablet","n","Non-ok"]
START, END = "<!-- LEADERBOARD:START -->", "<!-- LEADERBOARD:END -->"

def percent(x):
    return "—" if x is None else f"{100*x:.2f}%"

def accuracy(items):
    n = sum(r["columns"] for r in items)
    return sum(r["matched"] for r in items)/n if n else None

def report_rows():
    data = []
    prompts = json.loads((ROOT/"data/prompts/main.json").read_text())
    for p in sorted((ROOT/"results").glob("*.json")):
        r = json.loads(p.read_text())
        if r.get("track") != "main" or not r.get("model") or r.get("split") not in ("test","dev"):
            continue
        expected = {x["id"]:x["tier"] for x in prompts if x["split"] == r["split"]}
        actual = {x["id"]:x["tier"] for x in r["per_tablet"]}
        if r["tablets"] != len(expected) or actual != expected or len(r["per_tablet"]) != len(expected):
            continue
        # Refusals, empty and malformed model responses count zero. An API
        # rejection (e.g. missing credits) isn't a model response and is not ranked.
        if r["status"].get("missing",0) or r["status"].get("pending",0) or r["status"].get("rejected",0) or r["status"].get("billing_unknown",0):
            continue
        metrics = r["metrics"]
        per = r["per_tablet"]
        g = [accuracy([x for x in per if x["tier"] == t]) for t in "ABC"]
        data.append(dict(split=r["split"],model=r["model"],provider=r["provider"],
                         model_catalog_date=r.get("model_catalog_date","—"),run_date=r["run_date"],
                         sign_accuracy=metrics["sign_accuracy"],line_ser=metrics["line_ser"],mean_line_ser=metrics["mean_line_ser"],
                         numeral_accuracy=metrics["numeral_accuracy"],abstention_precision=metrics["abstention_precision"],
                         abstention_recall=metrics["abstention_recall"],searchable_lines=metrics["searchable_lines"],
                         ur3_accuracy=g[0],ob_accuracy=g[1],damaged_accuracy=g[2],
                         usd_per_tablet=r["cost_usd_per_tablet"],latency_s_per_tablet=r["latency_s_per_tablet"],n=r["tablets"],
                         non_ok=r["tablets"]-r["status"].get("ok",0),result=p.relative_to(ROOT).as_posix()))
    return sorted(data,key=lambda r:(r["split"],-r["sign_accuracy"],r["model"]))

def table(rows):
    out = ["| "+" | ".join(COLUMNS)+" |","| "+" | ".join(["---"]*len(COLUMNS))+" |"]
    for r in rows:
        vals = [f"[{r['model']}]({r['result']})",r["provider"],r["model_catalog_date"],r["run_date"],
                percent(r["sign_accuracy"]),percent(r["line_ser"]),percent(r["mean_line_ser"]),percent(r["numeral_accuracy"]),
                f"{percent(r['abstention_precision'])} / {percent(r['abstention_recall'])}",
                percent(r["searchable_lines"]),percent(r["ur3_accuracy"]),percent(r["ob_accuracy"]),
                percent(r["damaged_accuracy"]), "—" if r["usd_per_tablet"] is None else f"${r['usd_per_tablet']:.5f}",
                "—" if r["latency_s_per_tablet"] is None else f"{r['latency_s_per_tablet']:.1f}",str(r["n"]),str(r["non_ok"])]
        out.append("| "+" | ".join(vals)+" |")
    if not rows:
        out.append("| "+" | ".join(["No complete runs yet"]+["—"]*(len(COLUMNS)-1))+" |")
    return "\n".join(out)

def main():
    from report_coverage import main as coverage,summary
    coverage()
    rows=report_rows()
    g=summary()
    d=[r for r in g if r["track"]=="main" and r["split"]=="dev"]
    t=[r for r in g if r["track"]=="main" and r["split"]=="test"]
    text=f"\n\nOpenRouter attempts: {len(d)} development cohorts ({sum(r['rank_eligible'] for r in d)} rank eligible); {len(t)} test cohorts ({sum(r['rank_eligible'] for r in t)} rank eligible). See [coverage](results/attempt_coverage.csv) for failed or unfinished API attempts."
    text+="\n\n### Main-track test (178 tablets)\n\n"+table([r for r in rows if r["split"]=="test"])+"\n\n### Development screen (45 tablets; not a held-out ranking)\n\n"+table([r for r in rows if r["split"]=="dev"])+"\n\n"
    extension=[]
    for p in sorted((ROOT/"results").glob("*.json")):
        r=json.loads(p.read_text())
        if r.get("track")!="converted" or r.get("split")!="all" or r.get("tablets")!=55 or not r.get("model"):
            continue
        if any(r["status"].get(k,0) for k in ("missing","pending","rejected","billing_unknown")):
            continue
        extension.append((r,p))
    if extension:
        text+="### Hittite extension (55 converted-edition fragments; separate track)\n\n"
        text+="| Model | Sign accuracy | Line SER | Numeral accuracy | USD/tablet | n |\n|---|---:|---:|---:|---:|---:|\n"
        for r,p in sorted(extension,key=lambda x:-x[0]["metrics"]["sign_accuracy"]):
            m=r["metrics"]
            cost="—" if r["cost_usd_per_tablet"] is None else f'${r["cost_usd_per_tablet"]:.5f}'
            text+=f'| [{r["model"]}]({p.relative_to(ROOT)}) | {percent(m["sign_accuracy"])} | {percent(m["line_ser"])} | {percent(m["numeral_accuracy"])} | {cost} | {r["tablets"]} |\n'
        text+="\n"
    readme=ROOT/"README.md"
    old=readme.read_text()
    before, rest=old.split(START,1)
    _, after=rest.split(END,1)
    readme.write_text(before+START+text+END+after)
    with (ROOT/"leaderboard.csv").open("w",newline="") as f:
        fields=list(rows[0]) if rows else ["split","model","provider","sign_accuracy","n"]
        w=csv.DictWriter(f,fields,lineterminator="\n");w.writeheader();w.writerows(rows)

if __name__=="__main__":
    main()
