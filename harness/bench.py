#!/usr/bin/env python3
"""Run and score photo-to-ATF submissions."""
import argparse
import base64
import collections
import fcntl
import json
import os
import shlex
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path
import requests
from common import DATA, ROOT, digest, load, save, sha
from retrieval import ranks
from response_parser import normalized, parse_fields, redact
from scoring import SCORER_VERSION,SIDES,index,metrics,score

PROMPT="""Read the supplied photographs of the same cuneiform object. Return one JSON object with obverse and reverse arrays of ATF strings, one per physical line in reading order. Read columns in order. If the face is genuinely unplaced you may use an unplaced array. Omit edges, captions, line numbers, explanations, translations, museum marks and seal legends. Use x for an unreadable sign, [...] for a lost stretch, and [] for an unread face. Preserve numeral counts and units and determinatives. Use only the photographs. When a single cropped obverse is supplied, read only that face."""
API="https://openrouter.ai/api/v1"
def selection(a):
    rows=load(DATA/"prompts"/(a.track+".json"))
    rows=[r for r in rows if (a.split=="all" or r["split"]==a.split) and (not a.tier or r["tier"]==a.tier)]
    if a.ids:
        wanted=set(a.ids.split(","))
        if wanted-{r["id"] for r in rows}:raise ValueError("requested ID outside selected split/tier")
        rows=[r for r in rows if r["id"] in wanted]
    if a.limit:rows=rows[:a.limit]
    if not rows:raise ValueError("empty selection")
    return rows

def reading(x):
    if not isinstance(x,dict) or not x or set(x)-set(SIDES):raise ValueError("expected a JSON object of face arrays")
    for lines in x.values():
        if not isinstance(lines,list) or any(not isinstance(s,str) or not s.strip() for s in lines):raise ValueError("invalid physical line")
    return x

def inputs(row):
    files=[DATA/"photos"/v["file"] for v in row["images"]]
    if any(sha(p.read_bytes())!=v["sha256"] for p,v in zip(files,row["images"])):raise ValueError("photo checksum mismatch")
    return files

def infer(a):
    rows=selection(a)
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/".lock").open("w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.model:
            if a.budget is None or a.budget<=0:raise ValueError("provide a positive total USD budget")
            response=requests.get(API+"/models",timeout=30);response.raise_for_status()
            model=next(m for m in response.json()["data"] if m["id"]==a.model)
            if "image" not in model["architecture"]["input_modalities"]:raise ValueError("model does not accept images")
            rates={k:Decimal(str(model["pricing"].get(k) or 0)) for k in ("prompt","completion","request","image")}
            pricing=model["pricing"]
            # Reasoning can consume the completion allowance. Reserve any separately quoted charge.
            reasoning=Decimal(str(pricing.get("internal_reasoning") or 0))
            prompt_bound=max(rates["prompt"],Decimal(str(pricing.get("input_cache_write") or 0)),Decimal(str(pricing.get("input_cache_read") or 0)))
            headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]}
        for row in rows:
            out=a.out/(row["id"]+".json")
            system=a.model or a.command
            if out.exists():
                old=load(out)
                if old.get("system")!=system or old.get("input_hash")!=digest(row["images"]) or old.get("prompt_hash")!=sha(PROMPT.encode()):
                    raise ValueError("existing output belongs to other inputs or system")
                if old.get("status") not in {"ok","parsed","refused","unparseable"}:raise ValueError("existing incomplete attempt needs manual review")
                continue
            files=inputs(row)
            meta=dict(id=row["id"],system=system,input_hash=digest(row["images"]),prompt_hash=sha(PROMPT.encode()),status="pending",lines={},cost_usd=None)
            if a.model:
                prior=[load(p) for p in a.out.glob("*.json")]
                if any(v.get("status") not in {"ok","invalid","parsed","refused","unparseable"} or v.get("cost_usd") is None for v in prior):raise ValueError("unresolved earlier generation")
                bound=prompt_bound*model["context_length"]+(rates["completion"]+reasoning)*a.tokens+rates["request"]+rates["image"]*len(files)
                if sum((Decimal(str(v["cost_usd"])) for v in prior),Decimal())+bound>a.budget:raise ValueError("budget below worst-case reservation")
                meta["reserved_usd"]=str(bound)
            save(out,meta)
            raw_path=a.out/"attempts"/(row["id"]+".raw.json")
            raw=dict(id=row["id"],system=system,status="pending",raw_response_text=None)
            save(raw_path,raw)
            start=time.monotonic()
            try:
                if a.model:
                    content=[{"type":"text","text":PROMPT}]+[{"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+base64.b64encode(p.read_bytes()).decode()}} for p in files]
                    ceiling={k:float(v*(1000000 if k in {"prompt","completion"} else 1)) for k,v in rates.items()}
                    body=dict(model=a.model,messages=[dict(role="user",content=content)],max_tokens=a.tokens,provider={"max_price":ceiling},usage={"include":True})
                    result=requests.post(API+"/chat/completions",headers=headers,json=body,timeout=a.timeout)
                    raw.update(raw_response_text=redact(result.text),http_status=result.status_code)
                    save(raw_path,raw)
                    result.raise_for_status()
                    j=json.loads(raw["raw_response_text"]); usage=j["usage"]
                    meta.update(cost_usd=usage.get("cost"),generation=j.get("id"),served_model=j.get("model"),usage={k:usage.get(k) for k in ("prompt_tokens","completion_tokens")})
                    if meta["cost_usd"] is None:raise ValueError("missing provider billing receipt")
                    choice=j["choices"][0]; message=choice["message"]
                    response=message.get("content")
                    meta.update(finish_reason=choice.get("finish_reason"),refusal=message.get("refusal"))
                else:
                    request=json.dumps(dict(id=row["id"],prompt=PROMPT,images=[str(p) for p in files]))
                    proc=subprocess.run(shlex.split(a.command),input=request,text=True,capture_output=True,timeout=a.timeout)
                    response=redact(proc.stdout)
                    raw["raw_response_text"]=response
                    save(raw_path,raw)
                    proc.check_returncode()
                meta["raw_output"]=response
                meta.update(parse_fields(response,meta.get("refusal"),meta.get("finish_reason")))
            except Exception as exc:
                meta.update(status="error",error=type(exc).__name__)
                raise
            finally:
                meta["latency_s"]=time.monotonic()-start
                raw.update(status=meta["status"],generation=meta.get("generation"))
                save(raw_path,raw)
                save(out,meta)
            print(row["id"],meta["status"],meta["cost_usd"],flush=True)

def read_prediction(path,row):
    if not path.exists():return {},{},"missing"
    try:
        obj=load(path)
    except (ValueError,UnicodeDecodeError):
        return {},{},"invalid"
    if not isinstance(obj,dict):return {},{},"invalid"
    if "lines" not in obj:
        try:return reading(obj),{},"ok"
        except (ValueError,TypeError):return {},{},"invalid"
    if obj.get("id")!=row["id"]:raise ValueError("prediction ID mismatch")
    if "input_hash" in obj and obj["input_hash"]!=digest(row["images"]):raise ValueError("prediction input hash mismatch")
    status=obj.get("status","ok")
    if status not in {"ok","parsed"}:return {},obj,status
    try:return reading(obj["lines"]),obj,status
    except (ValueError,TypeError):return {},obj,"invalid"

def evaluate(a):
    if not a.pred.is_dir():raise ValueError("prediction folder does not exist")
    rows=selection(a)
    internal=DATA/"keys"/(a.track+".json")
    private=internal.exists()
    if not private and any(r["split"]!="dev" for r in rows):
        raise ValueError("test scoring requires the separately packaged answer key")
    key=load(internal if private else DATA/"dev"/(a.track+".json"))
    hashes=load(DATA/"hashes"/(a.track+".json"))
    if (private and set(hashes)!=set(key)) or any(digest(v)!=hashes.get(k) for k,v in key.items()):raise ValueError("answer key checksum mismatch")
    pred={};counts=collections.Counter();state=collections.Counter();cost=[];lat=[];detail=[]
    df=index(k["lines"] for k in key.values()) if private else {(x,y):n for x,y,n in load(DATA/"dev"/(a.track+"-df.json"))}
    for row in rows:
        rid=row["id"]
        pred[rid],meta,status=read_prediction(a.pred/(rid+".json"),row)
        c=score(key[rid]["lines"],pred[rid],df);counts.update(c);state[status]+=1
        detail.append(dict(id=rid,tier=row["tier"],status=status,**metrics(c)))
        if meta.get("cost_usd") is not None:cost.append(float(meta["cost_usd"]))
        if meta.get("latency_s") is not None:lat.append(float(meta["latency_s"]))
    report=dict(track=a.track,split=a.split,scorer=SCORER_VERSION,tablets=len(rows),status=dict(state),metrics=metrics(counts),per_tablet=detail,
                cost_usd_per_tablet=sum(cost)/len(rows) if len(cost)==len(rows) else None,
                latency_s_per_tablet=sum(lat)/len(rows) if len(lat)==len(rows) else None,retrieval={})
    if getattr(a,"wrong_tablet",False):
        if a.track!="main":raise ValueError("same-genre control currently defined for the main track")
        from wrong_tablet import wrong_tablet
        prov=load(DATA/"provenance/main.json")
        report["wrong_tablet"]=wrong_tablet({i:key[i]["lines"] for i in pred},pred,
                                            {i:prov[i]["genre"] for i in pred},df)
    tasks=load(DATA/("keys" if private else "dev")/"retrieval.json")
    if {k:digest(v) for k,v in tasks.items()}!=load(DATA/"hashes"/("retrieval.json" if private else "dev-retrieval.json")):raise ValueError("retrieval key checksum mismatch")
    for name,task in tasks.items():
        if task["track"]!=a.track:continue
        q={i:v for i,v in task["targets"].items() if i in pred}
        if not q:continue
        report["retrieval"][name]=ranks(task["gallery"],q,pred,task.get("controls"))
    if a.out:save(a.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in {"per_tablet","retrieval"}}|{"retrieval":{k:v["summary"] for k,v in report["retrieval"].items()}},indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    for name in ("run","score"):
        s=sub.add_parser(name)
        s.add_argument("--track",choices=["main","converted","split","join","witness"],default="main")
        s.add_argument("--split",choices=["dev","test","all"],default="test")
        s.add_argument("--tier",choices=list("ABC"));s.add_argument("--ids");s.add_argument("--limit",type=int)
        if name=="run":
            g=s.add_mutually_exclusive_group(required=True);g.add_argument("--command");g.add_argument("--model")
            s.add_argument("--budget",type=Decimal);s.add_argument("--out",type=Path,required=True)
            s.add_argument("--timeout",type=int,default=160);s.add_argument("--tokens",type=int,default=2048)
        else:s.add_argument("--pred",type=Path,required=True);s.add_argument("--out",type=Path);s.add_argument("--wrong-tablet",action="store_true",help="add same-catalogue-genre wrong-tablet control (main track; >=2 per genre)")
    a=p.parse_args()
    if a.limit is not None and a.limit<1:p.error("limit must be positive")
    if a.action=="run":infer(a)
    else:evaluate(a)

if __name__=="__main__":main()
