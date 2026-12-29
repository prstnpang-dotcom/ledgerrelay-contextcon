<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LedgerRelay · Filing review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f4ee;color:#132e32;font:16px/1.5 system-ui;font-variant-numeric:tabular-nums}header{background:#102f34;color:#fff}main,header div{max-width:1100px;margin:auto;padding:24px 30px}header div,nav,.spread{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}header div{padding-block:16px}header b{font-size:20px}header b:before{content:"";display:inline-block;width:12px;height:12px;border:3px double #83dfbf;border-radius:3px;margin-right:10px}a{color:inherit}header a,header span{color:#b1ddd1;font-size:14px}h1{font:normal clamp(2rem,4.2vw,3.1rem)/1.1 Georgia;margin:14px 0}h2{font-size:18px;margin:0 0 10px}h3,small{font:600 12px/1.45 system-ui;letter-spacing:.065em;text-transform:uppercase;color:#53706e;margin:0}p{margin:6px 0 14px}nav{border-block:1px solid #c7d0c9;padding:14px 0;margin:22px 0}select,input,button{font:inherit;color:inherit;background:white;border:1px solid #a7b9b3;padding:7px 10px;border-radius:6px}input{width:88px}button{cursor:pointer}button:hover{background:#daf6ea}section{background:#fff;border:1px solid #d3dbd4;border-radius:12px;padding:21px;min-width:0}article{display:grid;grid-template-columns:1fr 1fr;gap:16px}.mono,pre{font:14px/1.7 Consolas,monospace;overflow-wrap:anywhere;white-space:pre-wrap}#quotes{border-left:3px solid #00836b;background:#e7f7f1;padding:10px}#percent{font:36px/1.3 Georgia;color:#006853}.pass,.review{font-size:14px;font-weight:650;border-radius:5px;padding:4px 8px;color:#005c4b;background:#daf6ea}.review{background:#ffead2;color:#86390c}.warning{color:#89400e;background:#fff4df;padding:10px;font-size:14px}details{margin:12px 0}summary{cursor:pointer;text-decoration:underline;text-underline-offset:3px}pre{max-height:220px;overflow:auto;padding:10px;background:#f4f7f4}#bars>div{display:grid;grid-template-columns:108px 1fr 60px;align-items:center;font-size:14px;gap:12px;margin:8px 0}#bars b{text-align:right}#bars i{height:10px;border-radius:2px}hr{margin:18px 0;border:0;border-top:1px solid #d9e1db}footer{font-size:14px;line-height:1.6;color:#48635f;padding:20px 0}#test{font-weight:600}#verdict{margin-top:6px;display:inline-block}
@media(max-width:730px){article{grid-template-columns:1fr}main,header div{padding:16px}section{padding:16px}nav{margin:14px 0}body{font-size:15px}}
</style></head><body>
<header><div><b>LedgerRelay</b><span>ContextCon 08 &nbsp; / &nbsp; Recorded run</span><a href="dashboard.html">Original 10 cases ↗</a></div></header>
<main><h1>Did operating margin reach 10%?</h1>
<p>Follow a claim from its source lines to the review decision. All 18 filings are fictional.</p>
<nav><div><label for="pick">Filing &nbsp;</label><select id="pick"></select> <button id="next">Next →</button></div><div><button id="error">Show a unit error</button> <button id="reset">Reset</button></div></nav>
<article>
<section><h3>01 &nbsp; Extraction</h3><h2 id="title"></h2><div class="mono" id="quotes"></div>
<details><summary id="count">Open filing</summary><pre id="filing"></pre></details>
<hr><h3>02 &nbsp; Analyst → Reviewer</h3>
<p id="units"></p><div class="spread"><div id="percent"></div><div id="out"></div></div>
<div id="note"></div>
<details><summary>Inspect recovered Meko records</summary><pre id="proof"></pre></details></section>
<section><h3>03 &nbsp; Test a correction</h3><h2>How sensitive is the decision?</h2>
<label for="profit">Change operating profit &nbsp;</label><input type="number" id="profit" step="1" min="-1000000" max="1000000">
<p id="test" aria-live="polite"></p><p>What-if calculation only. A changed filing requires new evidence. The recorded run stays intact.</p>
<hr><h3>04 &nbsp; Model usage</h3><h2 id="saving"></h2><div id="bars"></div>
<p>Full passes the filing to each agent. Compact passes the same short evidence as Meko, directly.</p>
</section></article>
<footer><b>Whole study</b> · 30,381 full tokens vs 15,701 in each short path. All 18 verdicts matched in all arms. Raw five-part quality was 100% vs 97.78% for both short paths. Restart verified 36/36 records. The interactive calculator runs locally in the browser, with no API calls. <a href="https://github.com/prstnpang-dotcom/ledgerrelay-contextcon">Methods and source</a></footer>
</main>
<script>
const cases=DATA_BLOCK;
const el=id=>document.getElementById(id),put=(id,val)=>el(id).textContent=val;
const pick=el('pick'),profit=el('profit');
for(const row of cases)pick.add(new Option(row.name+' · '+row.lines.length+' lines',row.id));
function whatif(){
 const r=cases[pick.selectedIndex],p=profit.valueAsNumber,v=r.bound.revenue;
 if(!Number.isSafeInteger(p)||Math.abs(p)>1000000)return put('test','Enter a whole number between −1,000,000 and 1,000,000.');
 put('test',(100*p/v).toFixed(4)+'% · '+(10*p>=v?'Meets threshold':'Below threshold')+(p===r.bound.profit?' · original':' · revised, recheck sources'));
}
function draw(){
 const r=cases[pick.selectedIndex],b=r.bound,t=r.costs,rate=100*b.profit/b.revenue;
 put('title',r.name+' · USD millions');put('quotes',[b.revenue_line,b.profit_line].map(i=>r.lines[i-1]).join('\n'));
 put('count','View all '+r.lines.length+' source lines');put('filing',r.lines.join('\n'));
 put('units','Model output '+r.raw.toFixed(6)+' · source calculation '+b.profit+' ÷ '+b.revenue+' × 100');
 put('percent',rate.toFixed(4)+'%');put('out',r.review?'Claim supported':'Below threshold');el('out').className=r.review?'pass':'review';
 put('note',r.flags.length?'Unit check failed. The analyst returned a ratio in a percentage field. The final yes/no answer still matched.':'Source arithmetic agrees with the reported margin within 0.01 percentage points.');
 el('note').className=r.flags.length?'warning':'';
 put('proof','After restart · exact ID and content match\n'+r.ids.map((id,i)=>(i?'Analysis  ':'Evidence  ')+id).join('\n')+'\nIDs are pseudonymized in this release.');
 profit.value=b.profit;whatif();put('saving',(100*(1-t.meko/t.full)).toFixed(1)+'% fewer tokens on this filing');
 el('bars').replaceChildren();
 for(const [k,name,color] of [['full','Full report','#476a80'],['compact','Compact','#b47b29'],['meko','Meko','#007961']]){
   const div=document.createElement('div'),bar=document.createElement('i'),n=document.createElement('b');
   bar.style.cssText='background:'+color+';width:'+(100*t[k]/t.full)+'%';n.textContent=t[k];
   div.append(name,bar,n);el('bars').append(div);
 }
}
pick.onchange=draw;profit.oninput=whatif;el('error').onclick=()=>{pick.value=16;draw()};el('next').onclick=()=>{pick.selectedIndex=(pick.selectedIndex+1)%cases.length;draw()};el('reset').onclick=draw;pick.value=16;draw();
</script></body></html>
