#!/usr/bin/env python3
"""Run only the frozen 45 v1.3-dev inputs, with checkpointed reservations.

Keys are passed in environment variables. No request bodies or headers are saved.
OpenRouter actual billed usage; direct OpenAI costs conservatively estimated from
usage at standard non-cache rates. OpenAI counts input tokens before generation.
"""
import argparse, base64, concurrent.futures, datetime, json, math, os, sys, threading, time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"harness"))
from bench import PROMPT
from common import digest,load,save,sha
from response_parser import parse_fields
DATA=ROOT/"data/v1.3-dev"; CACHE=ROOT/"data/cache/v13-dev"
OUT=ROOT/"v1.3-dev"
OR="https://openrouter.ai/api/v1"; OA="https://api.openai.com/v1"; GG="https://generativelanguage.googleapis.com/v1beta"
MODELS={
 "fable":("OpenRouter","anthropic/claude-fable-5.2",2048),
 "maverick":("OpenRouter","meta-llama/llama-4-maverick",2048),
 "sol":("OpenAI","gpt-6.2-sol",4096),
 "carbon":("Gemini","gemini-4-carbon",4096)
}
# Ordering instruction supplements the original benchmark prompt, no gold metadata.
def prompt(row):
    order=", ".join(i["face"]+(f" tile {i['tile'][0]}/{i['tiles'][0]}" if i["tiles"]!=[1,1] else "") for i in row["images"])
    return PROMPT+" The supplied cropped face images are in this order: "+order+"."
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def clean(s):
    for n in ("OPENROUTER_API_KEY","OPENAI_API_KEY","GEMINI_API_KEY","GOOGLE_API_KEY"):
        if os.environ.get(n):s=s.replace(os.environ[n],"[REDACTED]")
    return s
def credit(headers):
    r=requests.get(OR+"/credits",headers=headers,timeout=30);r.raise_for_status()
    d=r.json()["data"];return float(d["total_credits"])-float(d["total_usage"])
def header(route):
    if route=="OpenRouter":return {"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]}
    if route=="OpenAI":return {"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"]}
    return {"x-goog-api-key":os.environ["GEMINI_API_KEY"]}
def read_inputs(row):
    return [(i,"data:image/jpeg;base64,"+base64.b64encode(b).decode()) for i in row["images"]
            for b in [(CACHE/i["file"]).read_bytes()] if sha(b)==i["sha256"]]
class Budget:
    def __init__(self,route,cap,h):
        self.route,self.cap,self.h=route,cap,h;self.lock=threading.Condition();self.active=0.;self.spent=0.;self.halt=False
        for p in OUT.glob("*/predictions/*.json"):
            x=load(p)
            if x.get("route")==route:
                if x["status"]=="pending":raise RuntimeError("Unresolved pending checkpoint")
                self.spent+=x["cost_usd"] if x["cost_usd"] is not None else x["reserved_usd"]
    def reserve(self,bound):
        with self.lock:
            while not self.halt and self.spent+self.active+bound>=self.cap and self.spent+bound<self.cap:
                self.lock.wait()
            if self.halt or self.spent+self.active+bound>=self.cap:return False
            if self.route=="OpenRouter":
                try: avail=credit(self.h)
                except Exception:self.halt=True;return False
                if avail-1<=bound+self.active:return False
            self.active+=bound;return True
    def finish(self,bound,cost,stop=False):
        with self.lock:
            self.active-=bound
            self.spent+=cost if cost is not None else bound
            self.halt |= stop or (cost is not None and cost>bound)
            self.lock.notify_all()
def infer(alias,row,budget,h,retry_inflight=False):
    route,model,tokens=MODELS[alias];folder=OUT/alias;path=folder/"predictions"/(row["id"]+".json")
    if path.exists():
        old=load(path)
        if not retry_inflight or old.get("http_status")!=402 or old.get("cost_usd")!=0:
            return
        err=json.loads(old.get("raw_response_text") or "{}").get("error",{})
        if err.get("metadata",{}).get("reason")!="in_flight_budget_exhausted":return
        # Explicit provider pre-dispatch rejection, not a billed generation.
        archive=folder/"rejections"/(row["id"]+"--"+old["started_utc"].replace(":","-")+".json")
        archive.parent.mkdir(parents=True,exist_ok=True)
        if archive.exists():raise RuntimeError("Duplicate rejection archive")
    else:
        archive=None
    ims=read_inputs(row);assert len(ims)==len(row["images"])
    text=prompt(row)
    if route=="OpenRouter":
        content=[{"type":"text","text":text}]+[{"type":"image_url","image_url":{"url":u}} for _,u in ims]
        # Fable's documented high-res patch ceiling is 4,784 tokens/image.
        # Allow 1,024 extra text/framing tokens and no cache writes requested.
        inp=1024+sum(min(4784,math.ceil(i["size"][0]/28)*math.ceil(i["size"][1]/28)) for i,_ in ims)
        if alias=="fable":rate=(.000008,.00004);bound=inp*rate[0]+tokens*rate[1]
        else:rate=(.00000035,.000001);bound=524288*rate[0]+tokens*rate[1]
        body={"model":model,"messages":[{"role":"user","content":content}],"max_tokens":tokens,
              "provider":{"max_price":{"prompt":rate[0]*1e6,"completion":rate[1]*1e6,"image":0,"request":0}},
              "usage":{"include":True}}
        url=OR+"/chat/completions";count=None
    elif route=="OpenAI":
        # Explicit original detail avoids the high-detail resizing cap.
        content=[{"type":"input_text","text":text}]+[{"type":"input_image","image_url":u,"detail":"original"} for _,u in ims]
        base={"model":model,"input":[{"role":"user","content":content}],"reasoning":{"effort":"medium"}}
        c=requests.post(OA+"/responses/input_tokens",headers=h,json=base,timeout=90)
        count=c.json().get("input_tokens") if c.ok else None
        if count is None:
            print(alias,row["id"],"input count failed HTTP",c.status_code,flush=True);return
        # Counting endpoint gives whole processed input; allow an extra 1024 tokens
        # and bill full uncached input at standard rates. No tools or fast tier.
        rate=(.000002,.00001) if count+1024<272000 else (.000004,.000015)
        bound=(count+1024)*rate[0]+tokens*rate[1]
        body=base|{"max_output_tokens":tokens,"store":False,"service_tier":"default"}
        url=OA+"/responses"
    else:
        # Direct Gemini availability checked before any paid requests.
        # This route is only enabled after permission and prices are verified.
        raise RuntimeError("Direct Gemini route not enabled: permission denied in preflight")
    if not budget.reserve(bound):
        print(alias,row["id"],"budget stop",flush=True);return
    rec=dict(id=row["id"],system=model,route=route,status="pending",input_hash=digest(row["images"]),
             prompt_hash=sha(text.encode()),max_output_tokens=tokens,started_utc=now(),reserved_usd=bound,
             counted_input_tokens=count,cost_usd=None,lines={},raw_response_text=None)
    if route=="OpenAI":rec.update(image_detail="original",reasoning_effort="medium",cost_kind="standard-rate upper estimate from returned usage")
    else:rec.update(cost_kind="OpenRouter usage.cost",image_detail="provider default")
    if archive is not None:path.replace(archive)
    save(path,rec)
    started=time.monotonic();stop=False
    try:
        r=requests.post(url,headers=h,json=body,timeout=240)
        rec.update(http_status=r.status_code,raw_response_text=clean(r.text))
        save(path,rec)
        j=json.loads(rec["raw_response_text"])
        if not r.ok:
            # Explicit HTTP rejections before generation. Ambiguous server faults
            # consume the reservation, with no retry.
            rec.update(status="rejected" if 400<=r.status_code<500 else "billing_unknown",
                       cost_usd=0 if 400<=r.status_code<500 else None)
            stop=r.status_code in (401,402,403,404,429)
        else:
            usage=j.get("usage") or {}
            rec.update(usage=usage,generation=j.get("id"),served_model=j.get("model"))
            if route=="OpenRouter":
                rec["cost_usd"]=usage.get("cost")
                choice=(j.get("choices") or [{}])[0];msg=choice.get("message") or {}
                text=msg.get("content");finish=choice.get("finish_reason");refusal=msg.get("refusal")
                if rec["cost_usd"] is None and rec["generation"]:
                    q=requests.get(OR+"/generation",params={"id":rec["generation"]},headers=h,timeout=30)
                    if q.ok:rec["cost_usd"]=q.json().get("data",{}).get("total_cost")
            else:
                if usage.get("input_tokens") is not None and usage.get("output_tokens") is not None:
                    rec["cost_usd"]=usage["input_tokens"]*rate[0]+usage["output_tokens"]*rate[1]
                text="".join(c["text"] for o in j.get("output",[]) if o.get("type")=="message" for c in o.get("content",[]) if c.get("type")=="output_text")
                refusal=next((c.get("refusal") for o in j.get("output",[]) if o.get("type")=="message" for c in o.get("content",[]) if c.get("type")=="refusal"),None)
                finish="length" if j.get("status")=="incomplete" else j.get("status")
            rec.update(raw_output=text,finish_reason=finish,refusal=refusal)
            rec.update(parse_fields(text,refusal,finish))
            if rec["cost_usd"] is None:rec["status"]="billing_unknown"
    except Exception as e:
        rec.update(status="billing_unknown",error=type(e).__name__)
    finally:
        rec["latency_s"]=time.monotonic()-started;save(path,rec)
        budget.finish(bound,rec["cost_usd"],stop)
        print(alias,row["id"],rec["status"],rec["cost_usd"],flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("model",choices=MODELS);p.add_argument("--cap",type=float,required=True);p.add_argument("--workers",type=int,default=3);p.add_argument("--wait-inputs",action="store_true");p.add_argument("--limit",type=int,default=45);p.add_argument("--retry-inflight",action="store_true");a=p.parse_args()
    route,model,_=MODELS[a.model]
    if route=="Gemini":raise SystemExit("Direct Gemini access denied during preflight.")
    cap=min(a.cap, 7.43240916 if route=="OpenRouter" else 5);h=header(route);b=Budget(route,cap,h)
    expected=[r["id"] for r in load(ROOT/"data/prompts/main.json") if r["split"]=="dev"][:a.limit]
    # An optional wait allows inference to overlap photo downloads. No job
    # dispatches until its manifest row and all exact image files exist.
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        submitted=set();jobs=[];start=time.monotonic()
        while len(submitted)<len(expected) and not b.halt:
            rows=[r for r in load(DATA/"inputs.json") if r["id"] in expected and r["id"] not in submitted]
            for r in rows:
                jobs.append(pool.submit(infer,a.model,r,b,h,a.retry_inflight));submitted.add(r["id"])
            if len(submitted)==len(expected) or not a.wait_inputs or time.monotonic()-start>900:break
            time.sleep(2)
        for job in concurrent.futures.as_completed(jobs):job.result()
    print("accounted",route,b.spent,flush=True)
if __name__=="__main__":main()
