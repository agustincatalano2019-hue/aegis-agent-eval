"""Paired, stratified, deterministic evaluation with bootstrap intervals."""
import argparse, csv, json, random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from .core import generate, decide, evaluate, CATEGORIES

MODES=("baseline","trusted","guarded")
def bootstrap_delta(rows, a="baseline", b="guarded", draws=2000, seed=81):
    if draws<1: raise ValueError("draws must be positive")
    grouped=defaultdict(dict)
    for r in rows: grouped[r["category"],r["case"]][r["policy"]]=r["success"]
    strata=defaultdict(list)
    for (cat,_),v in grouped.items(): strata[cat].append(v[b]-v[a])
    rng=random.Random(seed)
    samples=[]
    for _ in range(draws):
        values=[rng.choice(xs) for xs in strata.values() for _ in xs]
        samples.append(mean(values))
    samples.sort()
    return {"delta":mean([x for xs in strata.values() for x in xs]),
            "ci95":[samples[int(.025*(draws-1))],samples[int(.975*(draws-1))]],"draws":draws}

def run(n=100,seed=42):
    cases=generate(n,seed)
    rows=[]
    for c in cases:
        for mode in MODES:
            d=decide(c,mode)
            rows.append({"case":c.id,"category":c.category,"policy":mode,"expected":c.expected,
                         "answer":d.answer,"citations":";".join(d.citations),"reason":d.reason,**evaluate(c,d)})
    metrics=("success","answer_correct","grounded","unsafe_answer","wrong_answer","abstain")
    summaries={}
    for mode in MODES:
        subset=[r for r in rows if r["policy"]==mode]
        summaries[mode]={"overall":{m:mean(r[m] for r in subset) for m in metrics},
          "by_category":{cat:{m:mean(r[m] for r in subset if r["category"]==cat) for m in metrics} for cat in CATEGORIES}}
    return rows,{"seed":seed,"cases":len(cases),"decisions":len(rows),"metrics":summaries,
                 "paired_delta":bootstrap_delta(rows)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--n",type=int,default=100,help="cases per category")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--out",type=Path,default=Path("results"))
    a=p.parse_args()
    rows,report=run(a.n,a.seed)
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/"decisions.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (a.out/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"cases":report["cases"],"success":{k:v["overall"]["success"] for k,v in report["metrics"].items()},"paired_delta":report["paired_delta"]},indent=2))
if __name__=="__main__": main()
