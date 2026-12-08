#!/usr/bin/env python3
"""Verify the v1.3-dev frozen inputs, prediction receipts, controls and spend."""
from collections import Counter
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"harness"))
from common import load,digest,sha,save
from response_parser import parse_fields
from run_v13_dev import prompt,MODELS,OUT,DATA,CACHE
from scoring import SCORER_VERSION
def main():
    rows={r["id"]:r for r in load(ROOT/"data/prompts/main.json") if r["split"]=="dev"}
    native={r["id"]:r for r in load(DATA/"inputs.json")};assert set(rows)==set(native) and len(rows)==45
    imgs=[i for r in native.values() for i in r["images"]]
    assert len(imgs)==90 and len({i["sha256"] for i in imgs})==90
    for r in native.values():
        assert r["split"]=="dev" and r["license"]=="CC0-1.0"
        assert [i["face"] for i in r["images"]]==["obverse","reverse"]
        for i in r["images"]:
            assert i["region"][2:]==i["size"] and "/full/0/default.jpg" in i["url"]
            p=CACHE/i["file"]
            if p.exists():assert sha(p.read_bytes())==i["sha256"]
    scores=load(OUT/"scores.json");assert scores["scorer"]==SCORER_VERSION
    spend=Counter();unknown=Counter();coverage={};cnt=0
    for alias,(route,model,tokens) in MODELS.items():
        files=list((OUT/alias/"predictions").glob("*.json"))
        assert {p.stem for p in files}<=set(native)
        status=Counter()
        for p in files:
            r=load(p);cnt+=1;status[r["status"]]+=1
            assert r["status"]!="pending"
            assert r["system"]==model and r["route"]==route and r["id"]==p.stem
            assert r["input_hash"]==digest(native[p.stem]["images"])
            assert r["prompt_hash"]==sha(prompt(native[p.stem]).encode())
            assert r["max_output_tokens"]==tokens and "raw_response_text" in r
            if r["cost_usd"] is None:unknown[route]+=r["reserved_usd"]
            else:
                assert 0<=r["cost_usd"]<=r["reserved_usd"]+1e-9
                spend[route]+=r["cost_usd"]
            if r["status"] in {"ok","parsed","unparseable","refused"}:
                fields=parse_fields(r["raw_output"],r.get("refusal"),r.get("finish_reason"))
                assert all(r[k]==v for k,v in fields.items()),p
                assert r["raw_response_text"] is not None
                raw=json.loads(r["raw_response_text"])
                assert raw.get("id")==r["generation"] and raw.get("model")==r["served_model"]
                assert raw["usage"]==r["usage"]
                if route=="OpenRouter":
                    assert raw["choices"][0]["message"].get("content")==r["raw_output"]
                    if raw["usage"].get("cost") is not None:
                        assert raw["usage"]["cost"]==r["cost_usd"]
                elif route=="OpenAI":
                    t="".join(c["text"] for o in raw.get("output",[]) if o.get("type")=="message" for c in o.get("content",[]) if c.get("type")=="output_text")
                    assert t==r["raw_output"]
                    inp,out=raw["usage"]["input_tokens"],raw["usage"]["output_tokens"]
                    rate=(.000002,.00001) if inp<272000 else (.000004,.000015)
                    assert abs(r["cost_usd"]-(inp*rate[0]+out*rate[1]))<1e-9
        for p in (OUT/alias/"rejections").glob("*.json"):
            r=load(p);cnt+=1
            assert r["http_status"]==402 and r["cost_usd"]==0
            assert json.loads(r["raw_response_text"])["error"]["metadata"]["reason"]=="in_flight_budget_exhausted"
        assert dict(status)==scores["models"][alias]["status"]
        coverage[alias]=dict(status)
    assert spend["OpenRouter"]+unknown["OpenRouter"]<7.43240916
    assert spend["OpenAI"]+unknown["OpenAI"]<5 and spend["Gemini"]+unknown["Gemini"]<8
    receipt=dict(dev_tablets=len(rows),native_images=len(imgs),image_bytes=sum(i["bytes"] for i in imgs),
        unique_image_hashes=len({i["sha256"] for i in imgs}),attempt_receipts=cnt,coverage=coverage,
        spend_usd={r:spend[r] for r in ("OpenRouter","OpenAI","Gemini")},
        unknown_reserved_usd={r:unknown[r] for r in ("OpenRouter","OpenAI","Gemini")})
    save(OUT/"verification.json",receipt);print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
