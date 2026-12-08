#!/usr/bin/env python3
"""Screen image-input models on dev, then spend remaining budget on top-scoring test runs."""
import argparse
import base64
import concurrent.futures as cf
import csv
import datetime as dt
import fcntl
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
from decimal import Decimal as D
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from bench import API, PROMPT, inputs
from response_parser import PARSER_VERSION, parse_fields, redact
from common import DATA, digest, load, save, sha

# Distinct, capable representatives rather than pro/batch/tee variants or changing aliases.
DEFAULT = [
    "openai/gpt-6.2-astra", "openai/gpt-6.2-sol", "openai/gpt-6.1-terra",
    "anthropic/claude-fable-5.2", "anthropic/claude-opus-5.5",
    "anthropic/claude-sonnet-5.5", "anthropic/claude-haiku-5.5",
    "google/gemini-4-carbon", "google/gemini-4-neon", "google/gemini-4-hydrogen",
    "google/gemini-3.8-flash", "x-ai/grok-4.7", "qwen/qwen4-max",
    "qwen/qwen3-vl-235b-a22b-instruct", "qwen/qwen4-35b-a3b",
    "meta-llama/llama-4-maverick", "meta-llama/llama-4-scout",
    "mistralai/mistral-large-4-0", "mistralai/pixtral-large-2502",
    "meta/muse-wonder", "meta/muse-spark-open", "z-ai/glm-5.4",
    "moonshotai/kimi-k3.1-pro", "minimax/minimax-m4", "stepfun/step-5",
    "xiaomi/mimo-v2.6-pro", "nvidia/nemotron-3.5-super-vl",
    "deepseek/deepseek-v4.1-flash-1017", "cohere/command-a-plus",
    "tencent/hy4", "thinkingmachines/inkling-2-small",
]
TOKENS = 2048
# The request's max_tokens is an explicit generation ceiling. Only use that
# ceiling for families whose previous same-protocol receipts and the fresh
# probes obeyed it. Others retain the full advertised completion maximum
# (notably Grok, which billed 13,840 on a 2,048-token request).
# https://openrouter.ai/docs/api/api-reference/chat/send-chat-completion-request
CAPPED_COMPLETION = {
    "openai/gpt-6.2-astra", "openai/gpt-6.2-sol", "openai/gpt-6.1-terra",
    "anthropic/claude-fable-5.2", "anthropic/claude-opus-5.5", "anthropic/claude-sonnet-5.5",
    "google/gemini-4-carbon", "google/gemini-4-neon", "google/gemini-4-hydrogen",
    "google/gemini-3.8-flash", "qwen/qwen4-max", "z-ai/glm-5.4",
    "moonshotai/kimi-k3.1-pro", "meta-llama/llama-4-maverick", "meta-llama/llama-4-scout",
}
LEDGER = ROOT / "spend.csv"
FIELDS = ["timestamp_utc", "route", "model", "track", "split", "tablet", "generation", "status",
          "prompt_tokens", "completion_tokens", "cost_usd", "reserved_usd", "running_cost_usd"]


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def slug(model):
    return model.replace("/", "--").replace(":", "_")


def rate(model, key):
    return D(str(model["pricing"].get(key) or "0"))


def upper(model, row):
    # Reserve the entire advertised context unless published vendor image
    # limits provide a narrower bound (not an empirical cost extrapolation).
    # OpenAI patch-based inputs: max 30,000 patches per image, largest
    # documented multiplier 2.46; reserve 80,000 tokens per image.
    # https://developers.openai.com/api/docs/guides/images-vision
    # Claude high-resolution image ceiling 4,784 tokens; reserve 16,384/image.
    # https://platform.claude.com/docs/en/build-with-claude/vision
    # The fixed text prompt and message framing get another 4,096 tokens.
    model_id = model["id"]
    prompt_bound = model["context_length"]
    if model_id in {"openai/gpt-6.2-astra","openai/gpt-6.2-sol","openai/gpt-6.1-terra"}:
        prompt_bound = min(prompt_bound, 4096 + 80000*len(row["images"]))
    elif model_id in {"anthropic/claude-fable-5.2","anthropic/claude-opus-5.5","anthropic/claude-sonnet-5.5"}:
        prompt_bound = min(prompt_bound, 4096 + 16384*len(row["images"]))
    price_layers=[model["pricing"]]+model["pricing"].get("overrides",[])
    def maxrate(*keys):
        return max(D(str(layer.get(k) or 0)) for layer in price_layers for k in keys)
    prompt=maxrate("prompt","input_cache_read","input_cache_write","input_cache_write_1h")
    # Some reasoning models report more total completion tokens than the
    # requested visible-output limit. Use the advertised maximum for reservation.
    completion_bound = TOKENS if model["id"] in CAPPED_COMPLETION else max(TOKENS,model.get("top_provider",{}).get("max_completion_tokens") or model["context_length"])
    return (prompt * prompt_bound +
            completion_bound * (maxrate("completion")+maxrate("internal_reasoning")) +
            maxrate("request") + maxrate("image") * len(row["images"]))


class Budget:
    def __init__(self, cap):
        self.cap = min(D("48"), cap)
        self.credit_headers = None
        self.cv = threading.Condition()
        self.spent = D(0)
        self.uncertain = D(0)
        self.reserved = D(0)
        self.halted = False
        if LEDGER.exists():
            with LEDGER.open() as f:
                for row in csv.DictReader(f):
                    if not row["cost_usd"]:
                        # An ambiguous transport failure is charged against the cap
                        # at its entire preflight reservation, never assumed free.
                        self.uncertain += D(row["reserved_usd"])
                    else:
                        self.spent += D(row["cost_usd"])
        # Never resume if a billed or potentially billed pending file lacks
        # a ledger row (e.g. process interruption between checkpoint and ledger).
        recorded = {}
        if LEDGER.exists():
            with LEDGER.open() as f:
                recorded = {(r["model"],r["track"],r["split"],r["tablet"]):r for r in csv.DictReader(f)}
        for path in (ROOT/"predictions").glob("*/*/*.json"):
            rec = load(path)
            if not isinstance(rec,dict) or "reserved_usd" not in rec:
                continue
            track, split = path.parent.name.rsplit("-",1)
            receipt=recorded.get((rec["system"],track,split,rec["id"]))
            if not receipt or rec.get("status")=="pending" or rec.get("status")!=receipt["status"]:
                raise RuntimeError("Unreconciled prediction checkpoint: stop before new calls.")
            if rec.get("cost_usd") is not None and D(str(rec["cost_usd"]))!=D(receipt["cost_usd"]):
                raise RuntimeError("Prediction checkpoint differs from ledger.")

    def restrict_credit(self, credit, headers=None):
        # Leave at least $2 in the shared account. Check live credit before every dispatch.
        if credit is None or credit < D("2"):
            raise ValueError("No paid run: credit unavailable or below $2")
        self.credit_headers = headers
        self.cap = min(self.cap, self.spent + self.uncertain + credit - D("2"))

    def reserve(self, ceiling):
        with self.cv:
            if ceiling < 0:
                raise ValueError("negative advertised price")
            while not self.halted and self.spent + self.uncertain + ceiling < self.cap and self.spent + self.uncertain + self.reserved + ceiling >= self.cap:
                self.cv.wait()
            if self.halted or self.spent + self.uncertain + self.reserved + ceiling >= self.cap:
                return False
            if self.credit_headers is not None:
                try:
                    credit = available_credit(self.credit_headers)
                except Exception:
                    credit = None
                if credit is None or credit < D("2"):
                    self.halted = True
                    self.cv.notify_all()
                    return False
                if credit - D("2") <= self.reserved + ceiling:
                    return False
            self.reserved += ceiling
            return True

    def finish(self, ceiling, model, track, split, row, meta):
        with self.cv:
            self.reserved -= ceiling
            cost = meta.get("cost_usd")
            if cost is None:
                self.uncertain += ceiling
            else:
                amount = D(str(cost))
                if amount > ceiling or amount < 0:
                    self.halted = True
                self.spent += amount
            new = not LEDGER.exists()
            with LEDGER.open("a", newline="") as f:
                writer = csv.DictWriter(f, FIELDS,lineterminator="\n")
                if new:
                    writer.writeheader()
                usage = meta.get("usage", {})
                writer.writerow(dict(timestamp_utc=now(), route="OpenRouter", model=model, track=track, split=split, tablet=row["id"],
                                     generation=meta.get("generation"), status=meta["status"],
                                     prompt_tokens=usage.get("prompt_tokens"), completion_tokens=usage.get("completion_tokens"),
                                     cost_usd=cost, reserved_usd=str(ceiling), running_cost_usd=str(self.spent)))
                f.flush()
                os.fsync(f.fileno())
            self.cv.notify_all()


def pred_dir(model, track, split):
    return ROOT / "predictions" / slug(model) / f"{track}-{split}"


INPUT_LIMIT=re.compile(r"at most\s+\d+\s+image(?:\(s\)|s)?|too many images|(?:maximum|max|limit|exceed)[^.]{0,80}(?:images|image count|context|tokens|payload|size)|(?:image|context|request|payload)[^.]{0,80}(?:too large|limit exceeded|not supported|maximum)|only supports[^.]{0,80}images",re.I)

def input_limited(message):
    # A price cap or provider outage is infrastructure, not a reading failure.
    return bool(message and "max price" not in message.lower() and INPUT_LIMIT.search(message))

def call(model, track, split, row, budget, headers, retry_rejected=False, retry_input_rejected=False):
    mid = model["id"]
    dest = pred_dir(mid, track, split) / (row["id"] + ".json")
    if dest.exists():
        result = load(dest)
        if result.get("status") == "pending":
            raise RuntimeError("Unreconciled pending result")
        if result.get("input_hash") != digest(row["images"]) or result.get("prompt_hash") != sha(PROMPT.encode()) or result.get("system") != mid:
            raise RuntimeError("Existing predictions disagree with frozen run inputs")
        retryable = retry_rejected and result["status"] == "rejected" and result.get("note") in ("HTTP 402","HTTP 429")
        input_retry = retry_input_rejected and result["status"] == "rejected" and result.get("note") in ("HTTP 400","HTTP 404","HTTP 413","HTTP 422")
        if not (retryable or input_retry):
            return result
        # Preserve the original attempt in a separate artifact. Its cost remains
        # in the cumulative ledger; no billable successful generation is retried.
        archive = ROOT/"attempts"/slug(mid)/f"{track}-{split}"/(row["id"]+"--"+result["started_utc"].replace(":","-")+".json")
        archive.parent.mkdir(parents=True,exist_ok=True)
        if archive.exists():
            raise RuntimeError("Duplicate archived attempt")
        # Keep the original checkpoint until a new call is reserved.
    else:
        archive = None
    files = inputs(row)
    content = [{"type": "text", "text": PROMPT}] + [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()}}
        for p in files]
    ceiling = upper(model, row)
    if not budget.reserve(ceiling):
        return None
    if archive is not None:
        dest.replace(archive)
    result = dict(id=row["id"], system=mid, input_hash=digest(row["images"]), prompt_hash=sha(PROMPT.encode()),
                  status="pending", lines={}, cost_usd=None, reserved_usd=str(ceiling), started_utc=now(), route="OpenRouter")
    save(dest, result)
    # A separate raw artifact is evidence, not an additional billing receipt.
    # Checkpoint it before dispatch and immediately on response, before any
    # parsing or billing-receipt lookup can fail.
    raw_path = ROOT / "attempts" / slug(mid) / f"{track}-{split}" / (
        row["id"] + "--" + result["started_utc"].replace(":", "-") + ".raw.json")
    result["raw_attempt"] = raw_path.relative_to(ROOT).as_posix()
    raw = {k: result[k] for k in ("id", "system", "input_hash", "prompt_hash", "started_utc", "status")}
    raw["raw_response_text"] = None
    save(raw_path, raw)
    start = time.monotonic()
    try:
        max_price = {k: float(rate(model, k) * (1000000 if k in ("prompt", "completion") else 1))
                     for k in ("prompt", "completion", "request", "image")}
        result["price_ceiling"]=max_price
        body = dict(model=mid, messages=[dict(role="user", content=content)], max_tokens=TOKENS,
                    provider={"max_price": max_price}, usage={"include": True})
        response = requests.post(API + "/chat/completions", headers=headers, json=body, timeout=180)
        raw.update(http_status=response.status_code, raw_response_text=redact(response.text))
        save(raw_path, raw)
        if response.status_code in (400, 401, 402, 403, 404, 413, 422, 429):
            # API rejected request before successful generation; retain zero-scored attempt.
            result.update(status="rejected", cost_usd=0, note=f"HTTP {response.status_code}")
            try:
                error=json.loads(raw["raw_response_text"]).get("error",{})
                msg=str(error.get("message","")) if isinstance(error,dict) else str(error)
                if isinstance(error,dict):
                    error_raw=(error.get("metadata") or {}).get("raw")
                    try:
                        payload=json.loads(error_raw) if isinstance(error_raw,str) else error_raw
                        if isinstance(payload,dict):
                            inner=payload.get("error",payload)
                            if isinstance(inner,dict) and isinstance(inner.get("message"),str):
                                msg+=" | "+inner["message"]
                    except (ValueError,TypeError):
                        pass
                # Keep only a bounded diagnostic; never retain request headers or echoed secrets.
                msg=redact(msg)[:1200]
                result["api_error_message"]=msg
                if response.status_code in (400,404,413,422) and input_limited(msg):
                    result["status"]="input_rejected"
                    result["note"]=f"HTTP {response.status_code}: model/provider input limit"
            except (ValueError,TypeError,AttributeError):
                pass
            if response.status_code == 402:
                with budget.cv:
                    budget.halted = True
                    budget.cv.notify_all()
        else:
            j = json.loads(raw["raw_response_text"])
            usage = j.get("usage") or {}
            result.update(generation=j.get("id"), served_model=j.get("model"),
                          usage={k:usage.get(k) for k in ("prompt_tokens", "completion_tokens")},
                          cost_usd=usage.get("cost"))
            # Capture output even if a successful response omitted billing.
            choice = (j.get("choices") or [{}])[0] or {}
            message = choice.get("message") or {}
            result["finish_reason"] = choice.get("finish_reason")
            result["raw_output"] = message.get("content")
            result["refusal"] = message.get("refusal")
            fields = parse_fields(result["raw_output"], result["refusal"], result["finish_reason"])
            result.update(fields)
            result["parse_status"] = fields["status"]
            if result["cost_usd"] is None and result.get("generation"):
                # Some endpoints omit billing from the immediate response.
                for delay in (1, 3, 7):
                    time.sleep(delay)
                    receipt = requests.get(API + "/generation", params={"id":result["generation"]}, headers=headers, timeout=30)
                    if receipt.ok:
                        record = receipt.json().get("data", {})
                        if record.get("total_cost") is not None:
                            result["cost_usd"] = record["total_cost"]
                            break
            if result["cost_usd"] is None:
                result.update(status="billing_unknown", note=f"HTTP {response.status_code}; no cost receipt")
    except Exception as exc:
        # No automatic retry of an ambiguous billed request.
        result.update(status="billing_unknown", note=type(exc).__name__)
    finally:
        result["latency_s"] = time.monotonic() - start
        raw.update(status=result["status"], generation=result.get("generation"),
                   parse_status=result.get("parse_status"), note=result.get("note"))
        save(raw_path, raw)
        save(dest, result)
        budget.finish(ceiling, mid, track, split, row, result)
    return result


def score(model, track, split):
    mid = model["id"]
    directory = pred_dir(mid, track, split)
    rows = [r for r in load(DATA / "prompts" / f"{track}.json") if split=="all" or r["split"] == split]
    if not all((directory / (r["id"] + ".json")).is_file() for r in rows):
        return None
    out = ROOT / "results" / f"{slug(mid)}--{track}-{split}.json"
    if out.exists():
        old = load(out)
        if old.get("model") == mid and old.get("tablets") == len(rows) and not any(old.get("status",{}).get(k) for k in ("rejected","billing_unknown","pending","missing")):
            return old
    subprocess.run([sys.executable, str(ROOT / "harness/bench.py"), "score", "--track", track,
                    "--split", split, "--pred", str(directory), "--out", str(out)],
                   check=True, stdout=subprocess.DEVNULL, cwd=ROOT)
    report = load(out)
    report.update(model=mid, provider=mid.split("/")[0], api="OpenRouter",
                  model_catalog_date=dt.datetime.fromtimestamp(model["created"], dt.timezone.utc).date().isoformat(),
                  run_date=now()[:10], predictions=str(directory.relative_to(ROOT)),
                  prompt_sha256=sha(PROMPT.encode()),
                  release_date_kind="OpenRouter catalog creation date (not necessarily vendor release)",
                  release_source="https://openrouter.ai/"+mid)
    save(out, report)
    return report


def probe_rows(rows):
    # Two fixed tablets from the two largest genre strata.
    return [next(r for r in rows if r["tier"] == tier) for tier in ("A", "B")]


def available_credit(headers):
    response=requests.get(API+"/credits",headers=headers,timeout=30)
    if not response.ok:
        return None
    d=response.json()["data"]
    return D(str(d["total_credits"]))-D(str(d["total_usage"]))

def outstanding(model, track, split, rows, retry, input_retry=False):
    n=0
    for row in rows:
        dest=pred_dir(model,track,split)/(row["id"]+".json")
        if not dest.exists():
            n+=1
        elif retry or input_retry:
            r=load(dest)
            n+=r["status"]=="rejected" and ((retry and r.get("note") in ("HTTP 402","HTTP 429")) or (input_retry and r.get("note") in ("HTTP 400","HTTP 404","HTTP 413","HTTP 422")))
    return n

def estimate(results, remaining):
    vals = [D(str(r["cost_usd"])) for r in results if r is not None and r.get("cost_usd") is not None]
    if len(vals) < 1:
        return None
    # The global cap separately accounts for the full reservations of
    # ambiguous probes; estimate remaining successfully billed requests
    # from the observed receipts, if any.
    return max(vals) * D(remaining) * D("1.5")


def run_extension(args, models, headers):
    mid=args.hittite_model
    if mid not in models:
        raise ValueError("Hittite model is not an available image-input model")
    model=models[mid]
    budget=Budget(args.budget)
    budget.restrict_credit(available_credit(headers),headers)
    rows=load(DATA/"prompts/converted.json")
    probes=rows[:2]
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        receipts=[f.result() for f in [pool.submit(call,model,"converted","all",r,budget,headers,args.retry_rejected,args.retry_input_rejected) for r in probes]]
        e=estimate(receipts,outstanding(mid,"converted","all",rows,args.retry_rejected,args.retry_input_rejected))
        credit=available_credit(headers)
        if e is None or budget.halted or budget.spent+budget.uncertain+e>=budget.cap or (credit is not None and e>=credit):
            print("Hittite extension skipped: projected cost",e,"available credit",credit,flush=True)
        else:
            ids={r["id"] for r in probes}
            for f in [pool.submit(call,model,"converted","all",r,budget,headers,args.retry_rejected,args.retry_input_rejected) for r in rows if r["id"] not in ids]:
                f.result()
            report=score(model,"converted","all")
            if report:print("Hittite extension",mid,report["metrics"]["sign_accuracy"],flush=True)
    print("Final metered spend",budget.spent,"unresolved upper bound",budget.uncertain,flush=True)
    subprocess.run([sys.executable,str(ROOT/"scripts/update_leaderboard.py")],check=True)


def run_sweep(args):
    headers = {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]}
    catalog = requests.get(API + "/models", timeout=30)
    catalog.raise_for_status()
    models = {m["id"]:m for m in catalog.json()["data"] if "image" in m["architecture"]["input_modalities"]
              and "text" in m["architecture"]["output_modalities"]}
    if args.list:
        for mid in sorted(models):
            print(mid)
        return
    # Old predictions can be inspected and scored offline, but a v1.1
    # inference run must not silently reuse any legacy completions.
    for path in (ROOT/"predictions").glob("*/*/*.json"):
        previous=load(path)
        if previous.get("status") in ("ok","empty","invalid") and previous.get("parser_version") != PARSER_VERSION:
            raise ValueError("Legacy predictions present: prepare a fresh rerun workspace (RERUN_PLAN.md)")
    if args.hittite_model:
        run_extension(args,models,headers)
        return
    if args.model:
        selected = args.model
    else:
        # The pinned representatives seed v1. On future runs, add newly listed
        # canonical visual models, excluding variants, aliases and specialist outputs.
        cutoff = dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc).timestamp()
        excluded = re.compile(r"(?:^~|:|(?:^|[-/])(?:tiny|nano|mini|guard|embed|rerank|tts|audio|image-gen|ocr-only|pro|ultraspeed)(?:$|[-/]))", re.I)
        new = sorted(mid for mid,m in models.items()
                     if m["created"] >= cutoff and not excluded.search(mid)
                     and rate(m,"prompt") >= 0 and rate(m,"completion") >= 0)
        selected = list(dict.fromkeys(DEFAULT + new))
    available = [models[mid] for mid in selected if mid in models]
    if args.endpoint_price_ceiling:
        # Explicit single-model recovery only: use advertised maximum endpoint
        # rates to avoid excluding a route solely because it costs more than the catalog default.
        if len(available)!=1:
            raise ValueError("Endpoint ceiling requires exactly one available model")
        base=available[0]
        response=requests.get(API+"/models/"+base["id"]+"/endpoints",timeout=30)
        response.raise_for_status()
        endpoints=response.json()["data"]["endpoints"]
        if not endpoints:
            raise ValueError("No priced endpoints")
        layers=[base["pricing"]]+[e["pricing"] for e in endpoints]
        prices={k:str(max(D(str(p.get(k) or 0)) for p in layers)) for k in
                ("prompt","completion","request","image","input_cache_read","input_cache_write","input_cache_write_1h","internal_reasoning")}
        m=dict(base,pricing=prices,context_length=max([base["context_length"]]+[e["context_length"] for e in endpoints if e.get("context_length")]))
        m["top_provider"]=dict(base.get("top_provider") or {})
        m["top_provider"]["max_completion_tokens"]=max([m["top_provider"].get("max_completion_tokens") or TOKENS]+[e["max_completion_tokens"] for e in endpoints if e.get("max_completion_tokens")])
        available=[m]
        save(ROOT/"results"/f"{slug(base['id'])}-endpoint-ceiling.json",dict(model=base["id"],date=now(),source=API+"/models/"+base["id"]+"/endpoints",prices=prices,context_length=m["context_length"],max_completion_tokens=m["top_provider"]["max_completion_tokens"]))
    missing = sorted(set(selected)-set(models))
    selection_path=ROOT/"results"/"sweep-selection.json"
    if selection_path.exists():
        selection_path=ROOT/"results"/("sweep-selection-"+dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+".json")
    save(selection_path, dict(selected=selected, unavailable=missing,
         eligible_image_models=sorted(models), selection_note="Representative distinct capable families; rolling aliases, near duplicates, batch/TEE, tiny models excluded. Use --model for additional IDs."))
    snapshot=ROOT/"results/model-catalog.json"
    catalog=load(snapshot) if snapshot.exists() else dict(retrieved_utc=now(),source=API+"/models",models=[])
    captured={m["id"] for m in catalog["models"]}
    for m in available:
        if m["id"] not in captured:
            catalog["models"].append({k:m.get(k) for k in ("id","created","canonical_slug","context_length","architecture","pricing","top_provider")})
    save(snapshot,catalog)
    budget = Budget(args.budget)
    credit = available_credit(headers)
    budget.restrict_credit(credit,headers)
    print("Available credits before run",credit,flush=True)
    by_split = {split:[r for r in load(DATA/"prompts"/"main.json") if r["split"]==split] for split in ("dev","test")}
    # Checkpoint predictions after each call; one pool and shared reservation lock.
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        probes = probe_rows(by_split["dev"])
        prep = {m["id"]: [pool.submit(call,m,"main","dev",r,budget,headers,args.retry_rejected,args.retry_input_rejected) for r in probes] for m in available}
        accepted = []
        probe_report = []
        projected = D(0)
        for m in available:
            results = [f.result() for f in prep[m["id"]]]
            remaining = outstanding(m["id"],"main","dev",by_split["dev"],args.retry_rejected,args.retry_input_rejected)
            e = D(0) if not remaining else estimate(results, remaining)
            if e is not None and all(r is not None and r.get("status") in ("parsed","refused","unparseable","input_rejected") for r in results) and not budget.halted and budget.spent + budget.uncertain + projected + e < budget.cap and (credit is None or projected + e < credit):
                accepted.append(m)
                projected += e
            probe_report.append(dict(model=m["id"],statuses=[r and r.get("status") for r in results],costs_usd=[r and r.get("cost_usd") for r in results],estimate_usd=str(e),accepted=m in accepted))
            print("probe",m["id"],"statuses",[r and r.get("status") for r in results],"costs",[r and r.get("cost_usd") for r in results],"estimate",e,"accepted",m in accepted,flush=True)
        save(ROOT/"results"/("probe-summary.json" if args.probe_only else "stage-probes.json"),probe_report)
        if args.probe_only:
            return
        probe_ids = {r["id"] for r in probes}
        # Round-robin interleave families; dev screen completes before test promotion.
        future = {m["id"]:[] for m in accepted}
        for r in by_split["dev"]:
            if r["id"] in probe_ids:
                continue
            for m in accepted:
                future[m["id"]].append(pool.submit(call,m,"main","dev",r,budget,headers,args.retry_rejected,args.retry_input_rejected))
        dev = []
        for m in accepted:
            for f in future[m["id"]]:
                f.result()
            report = score(m,"main","dev")
            if report and all(k in ("parsed","refused","unparseable","input_rejected") for k in report["status"]):
                dev.append((report["metrics"]["sign_accuracy"],m))
                print("dev",m["id"],report["metrics"]["sign_accuracy"],"spent",budget.spent,flush=True)
        promoted = ([] if args.dev_only else sorted(dev,key=lambda z:(-z[0],z[1]["id"])))[:args.max_test_models]
        if not args.dev_only:
            save(ROOT/"results"/"promotion.json",dict(selected=[dict(model=m["id"],dev_sign_accuracy=a) for a,m in promoted]))
        test_decisions=[]
        for accuracy,m in promoted:
            if budget.halted:
                break
            # Test probe is separate, reusing those two predictions in the test cohort.
            rows = by_split["test"]
            probes = probe_rows(rows)
            receipts = [f.result() for f in [pool.submit(call,m,"main","test",r,budget,headers,args.retry_rejected,args.retry_input_rejected) for r in probes]]
            remaining = outstanding(m["id"],"main","test",rows,args.retry_rejected,args.retry_input_rejected)
            if not remaining:
                e=D(0)
            else:
                test_costs=[D(str(r["cost_usd"])) for r in receipts if r is not None and r.get("cost_usd") is not None]
                dev_report=score(m,"main","dev")
                dev_mean=dev_report.get("cost_usd_per_tablet") if dev_report else None
                # A complete 45-item cohort is a better planning basis than
                # maximum of two probes. The reserve enforces the actual cap.
                e=(max(D(str(dev_mean)),sum(test_costs)/len(test_costs))*D(remaining)*D("1.25")
                   if dev_mean is not None and test_costs else None)
            remaining_credit = available_credit(headers)
            if e is None or not all(r is not None and r.get("status") in ("parsed","refused","unparseable","input_rejected") for r in receipts) or budget.spent + budget.uncertain + e >= budget.cap or (remaining_credit is not None and e >= remaining_credit-D("2")):
                test_decisions.append(dict(model=m["id"],status="skipped",projected_usd=str(e),remaining_credit_usd=str(remaining_credit),reason="probe or budget gate"))
                save(ROOT/"results/test-decisions.json",test_decisions)
                print("skip test",m["id"],"estimated",e,flush=True)
                continue
            ignore = {r["id"] for r in probes}
            ordered=sorted((r for r in rows if r["id"] not in ignore),key=lambda r:-upper(m,r))
            for f in [pool.submit(call,m,"main","test",r,budget,headers,args.retry_rejected,args.retry_input_rejected) for r in ordered]:
                f.result()
            report = score(m,"main","test")
            complete=bool(report and all(k in ("parsed","refused","unparseable","input_rejected") for k in report["status"]))
            test_decisions.append(dict(model=m["id"],status="complete" if complete else "incomplete",projected_usd=str(e),remaining_credit_usd=str(remaining_credit)))
            save(ROOT/"results/test-decisions.json",test_decisions)
            if report:
                print("test",m["id"],report["metrics"]["sign_accuracy"],"spent",budget.spent,flush=True)
    print("Final metered spend",budget.spent,"unresolved upper bound",budget.uncertain,"halted",budget.halted,flush=True)
    subprocess.run([sys.executable,str(ROOT/"scripts/update_leaderboard.py")],check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list", action="store_true")
    p.add_argument("--model", action="append", help="Exact OpenRouter model ID; repeat to test more")
    p.add_argument("--budget", type=D, default=D("48"), help="Cumulative metered spend cap (USD, at most 48)")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--retry-rejected", action="store_true", help="Retry zero-charge HTTP 402/429 attempts; preserve their original artifacts")
    p.add_argument("--endpoint-price-ceiling",action="store_true",help="Explicit one-model retry with advertised max endpoint rates; still budget reserved")
    p.add_argument("--retry-input-rejected",action="store_true",help="Retry zero-charge input HTTP 400/404/413/422 for selected model IDs; retain receipts and classify confirmed input limits as zeros")
    p.add_argument("--dev-only", action="store_true")
    p.add_argument("--probe-only", action="store_true")
    p.add_argument("--max-test-models",type=int,default=8)
    p.add_argument("--hittite-model",help="Run the 55-fragment extension only if two-probe cost and credits fit")
    args = p.parse_args()
    if args.endpoint_price_ceiling and (not args.model or len(args.model)!=1 or not args.retry_input_rejected):
        p.error("--endpoint-price-ceiling requires one --model and --retry-input-rejected")
    if args.retry_input_rejected and not (args.model or args.hittite_model):
        p.error("--retry-input-rejected requires explicit model selection")
    if args.budget <= 0 or not 1 <= args.workers <= 32:
        p.error("positive budget and 1-32 workers required")
    if args.list:
        # Listing requires no credentials.
        os.environ.setdefault("OPENROUTER_API_KEY","")
        run_sweep(args)
        return
    with (ROOT/".sweep.lock").open("w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run_sweep(args)

if __name__ == "__main__":
    main()
