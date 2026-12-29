"""Generate a portable offline report with case-level evidence."""
from audit import audit, read, cases
from pathlib import Path
from html import escape
from statistics import mean,median
import json
folder=Path('evidence/bound')
rows=audit(folder,['full','meko'])+audit(Path('evidence/compact'),['compact'])
traces=[json.loads(s) for s in (folder/'runs.jsonl').read_text().splitlines()]
def trace(i,m):
    return next(t for t in traces if t['case']==i and t['mode']==m)
def group(m):
    return sorted([r for r in rows if r['arm']==m],key=lambda r:r['case'])
def total(m):
    return sum(r['tokens'] for r in group(m))
saving=100*(1-total('meko')/total('full'))
s="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>LedgerRelay • Evidence review</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f5f0;color:#142e36;font:16px/1.5 system-ui;font-variant-numeric:tabular-nums}
main{max-width:990px;margin:auto;padding:5vw 4vw}header{border-top:4px solid;padding:16px 0;font-size:12px;letter-spacing:.14em;font-weight:bold}
h1{font:normal clamp(36px,5vw,62px)/1.05 Georgia;margin:24px 0 14px;letter-spacing:-.035em}h2{font-size:21px;margin:36px 0 12px}
em{color:#00776b;font-style:normal}p{max-width:760px;color:#43585e}section{background:white;border:1px solid #d7ded9;border-radius:12px;padding:20px;margin:24px 0;overflow:auto}
table{border-collapse:collapse;width:100%;min-width:590px}th,td{text-align:right;padding:10px 5px;border-bottom:1px solid #ddd}th{font-size:12px}td:first-child,th:first-child{text-align:left}
.bar{height:9px;margin:6px 0;background:#536f88;border-radius:3px}.meko{background:#008573}.compact{background:#ac792e}
summary{cursor:pointer;display:grid;grid-template-columns:24px 1fr 1fr 118px;gap:12px;align-items:center;padding:14px 0}details{border-bottom:1px solid #c5d1cf}summary:hover{color:#00776b}small{font-size:13px;color:#486267}pre{white-space:pre-wrap;background:#132d36;color:#edf7ef;padding:20px;border-radius:8px;overflow-wrap:anywhere}footer{margin:36px 0}a{color:#006b64}
@media(max-width:600px){summary{grid-template-columns:20px 1fr 92px}summary div{grid-column:2/4;grid-row:2}section{padding:10px}body{font-size:14px}}
</style><main><header>LEDGERRELAY &nbsp; / &nbsp; CONTEXTCON 08 &nbsp; · &nbsp; LOCAL RUN</header>"""
s+=f"""<h1><em>{saving:.2f}% fewer tokens</em><br>with a narrower evidence trail</h1>
<p>Three agents check whether FY26 operating margin reaches 10%. Ten fictional filings, paired by report. Results below use the revised extractor on previously inspected examples.</p>
<section><table><tr><th>Handoff</th><th>Total tokens</th><th>Per case</th><th>Mean s</th><th>Median s</th><th>Verdicts</th><th>Quality</th></tr>"""
for m,label in [('full','Full report'),('meko','Meko memory'),('compact','Compact local')]:
    g=group(m)
    times=[r['seconds'] for r in g]
    s+=f"""<tr><td>{label}<div class="bar {m}" style="width:{100*total(m)/total('full')}%"></div></td>
    <td>{total(m):,}</td><td>{total(m)/10:.1f}</td><td>{mean(times):.2f}</td><td>{median(times):.2f}</td>
    <td>{sum(r['verdict'] for r in g)}/10</td><td>{mean(r['quality'] for r in g):.0%}</td></tr>"""
s+="""</table><small>Direct API cost $0 for every run. Local compute and embedding work are outside the token meter.</small></section>
<p>The compact control matched Meko’s token count. Sending fewer lines explains the saving here. Meko added persistence and retrieval, with extra latency.</p>
<h2>Inspect the evidence</h2><small>Expand a report for the source and retrieved records. Blue = full prompt path · Green = Meko path. Bars show total model tokens.</small>"""
for a,b in zip(group('full'),group('meko')):
    i=a['case']
    r=trace(i,'meko')
    c=cases[i-1]
    excerpt='\n'.join(c['lines'])
    hits='\n'.join(h['text'] for h in r['operations'][-1]['hits'])
    verdict=lambda v:'Pass' if v else 'Fail'
    s+=f"""<details><summary><b>+</b><strong>{i:02} · {escape(c['name'])}</strong><div><div class=bar style="width:{a['tokens']/8}%"></div><div class="bar meko" style="width:{b['tokens']/8}%"></div></div><span>{a['tokens']} → {b['tokens']}</span></summary>
    <b>Human: {verdict(b['expected'])} · Full: {verdict(a['predicted'])} · Meko: {verdict(b['predicted'])}</b>
    <p>Reference margin {b['margin_target']}% · Full {a['seconds']:.2f}s · Meko {b['seconds']:.2f}s</p>
    <pre>FILING / USD million\n{escape(excerpt)}\n\nREVIEWER RETRIEVAL\n{escape(hits)}</pre></details>"""
s+="""<footer>Quality averages revenue, profit, paired citations, margin and human verdict. <a href="evidence/bound/scores.csv">Download scores</a> · <a href="docs/REPORT.md">First run and limitations</a></footer></main></html>"""
Path('dashboard.html').write_text(s,encoding='utf-8')
