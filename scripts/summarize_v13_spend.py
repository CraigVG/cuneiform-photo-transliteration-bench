#!/usr/bin/env python3
"""Record final live OpenRouter credit and conservative direct-OpenAI accounting."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"harness"))
from run_v13_dev import OUT,credit,header
from common import load,save
def main():
    v=load(OUT/"verification.json")
    rows=[load(p) for p in (OUT/"sol/predictions").glob("*.json")]
    # Input-token-count endpoint has no returned billing receipt. Report the
    # conservative what-if cost at input rates, including first probe count
    # done before the formal inference run (21,191 tokens).
    tokens=sum(r.get("counted_input_tokens") or 0 for r in rows)+21191
    count_upper=tokens*0.000002
    direct=v["spend_usd"]["OpenAI"]
    final=credit(header("OpenRouter"))
    receipt=dict(openrouter_start_credit=8.43240916,openrouter_final_credit=final,
                 openrouter_metered=v["spend_usd"]["OpenRouter"],
                 openai_generation_estimate=direct,openai_count_tokens=tokens,
                 openai_count_if_billed_at_input_rate=count_upper,
                 openai_plus_count_upper=direct+count_upper,
                 gemini_generation_estimate=0,gemini_preflight={"gemini_key_http":403,"alternate_key_http":400})
    assert final>=1 and receipt["openai_plus_count_upper"]<5
    save(OUT/"run_receipt.json",receipt)
    print(receipt)
if __name__=="__main__":main()
