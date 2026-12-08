#!/usr/bin/env python3
"""Regenerate tables from scored complete cohorts; never rank incomplete cohorts."""
import csv
import json
from report_coverage import summary
from pathlib import Path
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["Model","Route","Placement","Release/catalog date¹","Run date (UTC)","Sign accuracy ↑",
           "Line SER ↓","Mean line SER ↓","Numeral accuracy ↑","Abst. P/R","Searchable lines ↑",
           "Ur III ↑","OB ↑","Damaged ↑","USD/tablet","s/tablet","n","Non-ok","Parsed¹¹","Refused¹¹","Unparseable¹¹","Unknown legacy","Rerun"]
START, END = "<!-- LEADERBOARD:START -->", "<!-- LEADERBOARD:END -->"
COVERAGE_START, COVERAGE_END = "<!-- COVERAGE:START -->", "<!-- COVERAGE:END -->"

def percent(x):
    return "—" if x is None else f"{100*x:.2f}%"

def accuracy(items):
    n = sum(r["columns"] for r in items)
    return sum(r["matched"] for r in items)/n if n else None

def report_rows():
    data = []
    controls = {r["split"]:r["metrics"]["sign_accuracy"] for p in (ROOT/"results").glob("control--genre-template--main-*.json") for r in [json.loads(p.read_text())]}
    coverage = {(r["model"],r["track"],r["split"]):r for r in summary()}
    prompts = json.loads((ROOT/"data/prompts/main.json").read_text())
    for p in sorted((ROOT/"results").glob("*.json")):
        r = json.loads(p.read_text())
        if not isinstance(r,dict) or r.get("track") != "main" or not r.get("model") or r["model"].startswith("control/") or r.get("split") not in ("test","dev"):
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
        parsing = coverage.get((r["model"],r["track"],r["split"]), {})
        data.append(dict(split=r["split"],model=r["model"],provider=r["provider"],
                         model_catalog_date=r.get("model_catalog_date","—"),run_date=r["run_date"],api=r.get("api","OpenRouter"),
                         control_accuracy=controls.get(r["split"]),
                         beats_control=metrics["sign_accuracy"]>controls[r["split"]] if r["split"] in controls else None,
                         sign_accuracy=metrics["sign_accuracy"],line_ser=metrics["line_ser"],mean_line_ser=metrics["mean_line_ser"],
                         numeral_accuracy=metrics["numeral_accuracy"],abstention_precision=metrics["abstention_precision"],
                         abstention_recall=metrics["abstention_recall"],searchable_lines=metrics["searchable_lines"],
                         ur3_accuracy=g[0],ob_accuracy=g[1],damaged_accuracy=g[2],
                         usd_per_tablet=r["cost_usd_per_tablet"],latency_s_per_tablet=r["latency_s_per_tablet"],n=r["tablets"],
                         non_ok=r["tablets"]-r["status"].get("ok",0)-r["status"].get("parsed",0),
                         **{k:parsing.get(k) for k in ("model_responses","parsed","parsed_empty","refused","unparseable","legacy_unknown",
                            "raw_retained","unicode_signs","parse_rate","refusal_rate","unparseable_rate","unknown_rate","rerun_needed")},
                         result=p.relative_to(ROOT).as_posix()))
    rows = sorted(data,key=lambda r:(r["split"],-r["sign_accuracy"],r["model"]))
    rank = 0
    for row in rows:
        row["placement"] = "Dev screen" if row["split"] == "dev" else "Below/equal control"
        if row["split"] == "test" and row["beats_control"]:
            rank += 1
            row["placement"] = str(rank)
        elif row["split"] == "test" and row["beats_control"] is None:
            row["placement"] = "No control"
    return rows

def audited_rate(r, key):
    value = r.get(key)
    if value is None:
        return "—"
    return ("≥" if r.get("legacy_unknown") else "") + percent(value)


def parse_cells(r):
    return [audited_rate(r,k) for k in ("parse_rate","refusal_rate","unparseable_rate")] + [
        percent(r.get("unknown_rate")), "Yes" if r.get("rerun_needed") else ("No" if r.get("rerun_needed") is False else "—")]


def coverage_table(groups):
    cols = ["Model","Track / split","Responses / expected","Parsed¹¹","Empty parsed","Refused¹¹","Unparseable¹¹",
            "Unknown legacy","Raw retained","Unicode signs flagged","Rerun"]
    out = ["| "+" | ".join(cols)+" |","| "+" | ".join(["---"]*len(cols))+" |"]
    for r in groups:
        parsed_rate, refused, unparseable, unknown, rerun = parse_cells(r)
        out.append("| "+" | ".join([r["model"],r["track"]+" / "+r["split"],f'{r["model_responses"]}/{r["expected"]}',
                    parsed_rate,str(r["parsed_empty"]),refused,unparseable,unknown,str(r["raw_retained"]),
                    str(r["unicode_signs"]),rerun])+" |")
    return "\n".join(out)


def table(rows, empty_message="No complete runs yet"):
    out = ["| "+" | ".join(COLUMNS)+" |","| "+" | ".join(["---"]*len(COLUMNS))+" |"]
    for r in rows:
        vals = [f"[{r['model']}]({r['result']})",r["api"],r["placement"],r["model_catalog_date"],r["run_date"],
                percent(r["sign_accuracy"]),percent(r["line_ser"]),percent(r["mean_line_ser"]),percent(r["numeral_accuracy"]),
                f"{percent(r['abstention_precision'])} / {percent(r['abstention_recall'])}",
                percent(r["searchable_lines"]),percent(r["ur3_accuracy"]),percent(r["ob_accuracy"]),
                percent(r["damaged_accuracy"]), "—" if r["usd_per_tablet"] is None else f"${r['usd_per_tablet']:.5f}",
                "—" if r["latency_s_per_tablet"] is None else f"{r['latency_s_per_tablet']:.1f}",str(r["n"]),str(r["non_ok"])]+parse_cells(r)
        out.append("| "+" | ".join(vals)+" |")
    if not rows:
        out.append("| "+" | ".join([empty_message]+["—"]*(len(COLUMNS)-1))+" |")
    return "\n".join(out)

def coverage_banner(rows):
    plan_path=ROOT/"results/execution-plan.json"
    promotion_path=ROOT/"results/promotion.json"
    if not plan_path.exists():
        return "> **Provisional v1.2.** No execution plan."
    plan=json.loads(plan_path.read_text())
    screened=set(plan["dev_screen"])
    incomplete_dev=sorted(screened-{r["model"] for r in rows if r["split"]=="dev"})
    promoted=[p["model"] for p in json.loads(promotion_path.read_text())["selected"]] if promotion_path.exists() else []
    incomplete_test=sorted(set(promoted)-{r["model"] for r in rows if r["split"]=="test"})
    ndev=len(screened)-len(incomplete_dev)
    ntest=len(promoted)-len(incomplete_test)
    prefix=f"{len(plan['probe_models'])} models probed; {ndev}/{len(screened)} selected development cohorts and {ntest}/{len(promoted) if promoted else plan['max_test_models']} promoted test cohorts complete."
    excluded=len(plan["probe_models"])-len(screened)
    note=f"{excluded} models exited after the two-probe eligibility gate. Public gold and possible training contamination prevent a claim of unseen-image generalization."
    missing=[]
    if incomplete_dev: missing.append("incomplete dev: "+", ".join(incomplete_dev))
    if not promotion_path.exists(): missing.append("test promotion not executed")
    if incomplete_test: missing.append("incomplete test: "+", ".join(incomplete_test))
    if len(promoted)<min(plan["max_test_models"],len(screened)) and promotion_path.exists():
        missing.append("fewer than the planned number of promotions")
    if missing:
        return "> **Provisional v1.2.** "+prefix+" "+note+" Remaining: "+"; ".join(missing)+"."
    return "> **Coverage and contamination.** "+prefix+" "+note


def main():
    from report_coverage import main as coverage
    coverage()
    rows=report_rows()
    g=summary()
    d=[r for r in g if r["track"]=="main" and r["split"]=="dev"]
    t=[r for r in g if r["track"]=="main" and r["split"]=="test"]
    text=f"\n\nAPI attempts: {len(d)} development cohorts ({sum(r['rank_eligible'] for r in d)} complete); {len(t)} test cohorts ({sum(r['rank_eligible'] for r in t)} complete). See [coverage](results/attempt_coverage.csv) for failed or unfinished API attempts and [test cost decisions](results/test-decisions.json) for budget exclusions."
    for split in ("dev","test"):
        path = ROOT/"results"/f"control--genre-template--main-{split}.json"
        if path.exists():
            control = json.loads(path.read_text())
            text+=f"\n\nNo-reading control ({split}): **{percent(control['metrics']['sign_accuracy'])}** on {control['tablets']} tablets. Uses only genre and a representative development text (leave-one-out for dev, no held-out labels for test). [Scores]({path.relative_to(ROOT)})."
    text+="\n\n### Main-track test (178 tablets; placed above control)\n\n"+table([r for r in rows if r["split"]=="test" and r["beats_control"]], "No model exceeded the control")+"\n\n"
    text+="### Completed test runs that did not place\n\n"+table([r for r in rows if r["split"]=="test" and not r["beats_control"]])+"\n\n"
    text+="### Development screen (45 tablets; not a held-out ranking)\n\n"+table([r for r in rows if r["split"]=="dev"])+"\n\n"
    text+="### Parse audit — every attempted cohort\n\n"
    text+=coverage_table(g)+"\n\n"
    text+=("¹¹ Parse, refusal and unparseable rates use returned model responses as the denominator; verified deterministic input limitations are scored zero but excluded from that denominator. "
           "Explicit empty arrays are parsed but earn zero reading credit. Every v1.2 paid attempt retains an independently saved raw response (null only when no HTTP response arrived). "
           "Historical v1.0 and v1.1 results remain accessible in Git history, but are not mixed into these scores.\n\n")
    extension=[]
    for p in sorted((ROOT/"results").glob("*.json")):
        r=json.loads(p.read_text())
        if not isinstance(r,dict) or r.get("track")!="converted" or r.get("split")!="all" or r.get("tablets")!=55 or not r.get("model"):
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
    updated=before+START+text+END+after
    if COVERAGE_START in updated:
        first, rest=updated.split(COVERAGE_START,1)
        _, last=rest.split(COVERAGE_END,1)
        updated=first+COVERAGE_START+"\n"+coverage_banner(rows)+"\n"+COVERAGE_END+last
    readme.write_text(updated)
    with (ROOT/"leaderboard.csv").open("w",newline="") as f:
        fields=list(rows[0]) if rows else ["split","model","provider","sign_accuracy","n"]
        w=csv.DictWriter(f,fields,lineterminator="\n");w.writeheader();w.writerows(rows)

if __name__=="__main__":
    main()
