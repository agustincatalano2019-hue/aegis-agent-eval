"""Multi-seed stress suite and failure taxonomy."""
import json, argparse
from pathlib import Path
from collections import Counter
from statistics import mean
from .core import generate,decide,evaluate
def run(seeds, n):
    output=[]
    for seed in seeds:
        cases=generate(n,seed)
        failures=Counter()
        metrics=[]
        for c in cases:
            d=decide(c)
            r=evaluate(c,d)
            metrics.append(r)
            if not r["success"]: failures[(c.category,d.reason)]+=1
        output.append({"seed":seed,"cases":len(cases),"success":mean(r["success"] for r in metrics),
                       "failures":[{"category":k[0],"reason":k[1],"count":v} for k,v in sorted(failures.items())]})
    return {"runs":output,"total_cases":sum(r["cases"] for r in output),"mean_success":mean(r["success"] for r in output)}
def main():
    p=argparse.ArgumentParser();p.add_argument("--n",type=int,default=100);p.add_argument("--seeds",nargs="+",type=int,default=[7,19,42,81,123]);p.add_argument("--out",type=Path,default=Path("results/stress.json"));a=p.parse_args();a.out.write_text(json.dumps(run(a.seeds,a.n),indent=2)+"\n")
if __name__=="__main__":main()
