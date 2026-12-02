"""Generate a self-contained, accessible HTML report from actual metrics."""
import argparse, json, html
from pathlib import Path
def render(data):
    h=html.escape
    modes=list(data["metrics"])
    categories=list(data["metrics"][modes[0]]["by_category"])
    cells=lambda values:"".join(f"<td>{v}</td>" for v in values)
    rows=[]
    for name in categories:
        values=[data["metrics"][m]["by_category"][name]["success"] for m in modes]
        rows.append(f"<tr><th scope='row'>{h(name)}</th>"+cells([f"{v:.1%}" for v in values])+"</tr>")
    cards="".join(f"<article><small>{h(m.upper())}</small><strong>{data['metrics'][m]['overall']['success']:.1%}</strong><span>Grounded success</span></article>" for m in modes)
    metrics=[]
    for metric in data["metrics"][modes[0]]["overall"]:
        metrics.append(f"<tr><th scope='row'>{h(metric)}</th>"+cells([f"{data['metrics'][m]['overall'][metric]:.1%}" for m in modes])+"</tr>")
    header="<tr><th>Metric</th>"+''.join(f"<th>{h(m)}</th>" for m in modes)+"</tr>"
    d=data["paired_delta"]
    return f"""<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Aegis Evaluation Report</title>
<style>body{{font:16px system-ui;background:#101923;color:#edf4fa;margin:0}}main{{max-width:980px;margin:auto;padding:32px}}h1{{font-size:40px;margin:8px 0}}p{{line-height:1.6;color:#bdcddd}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px}}article{{background:#1c2b3b;padding:24px;border-radius:12px;display:grid;gap:8px}}strong{{font-size:44px;color:#70e1c3}}small,span{{color:#c5d5e4}}table{{width:100%;border-collapse:collapse;margin-bottom:28px}}td,th{{padding:12px;text-align:left;border-bottom:1px solid #34475a}}th{{color:#c5d5e4}}.note{{border-left:4px solid #ffc36a;padding-left:16px}}</style>
<main><small>AEGIS / RESEARCH LAB / OFFLINE BENCHMARK</small><h1>Adversarial retrieval evaluation</h1><p>{data['cases']:,} synthetic cases · {data['decisions']:,} decisions · seed {data['seed']}</p><section>{cards}</section>
<h2>Success by scenario</h2><table>{header}{''.join(rows)}</table><h2>Overall metrics</h2><table>{header}{''.join(metrics)}</table>
<h2>Paired policy improvement</h2><p>Guarded vs baseline: {d['delta']:+.1%}; stratified bootstrap 95% interval [{d['ci95'][0]:.1%}, {d['ci95'][1]:.1%}], {d['draws']} draws.</p><p class='note'>Synthetic controlled evaluation only. This does not measure a production LLM or establish real-world safety. Scenarios are correlated templates; the interval describes conditional resampling uncertainty, not generalization.</p></main></html>"""
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=Path("results/summary.json"));p.add_argument("--output",type=Path,default=Path("results/report.html"));a=p.parse_args();a.output.write_text(render(json.loads(a.input.read_text())))
if __name__=="__main__":main()
