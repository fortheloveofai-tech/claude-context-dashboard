"""
generate_dashboard.py — Claude Code Context Health Dashboard Generator
Part of the claude-context-dashboard skill.

Takes the JSON blob from extract_data.py and produces a self-contained HTML file.

Usage:
    python3 generate_dashboard.py --data /tmp/session_data.json --output dashboard.html
    python3 generate_dashboard.py --data /tmp/session_data.json --output drilldown.html --mode drilldown
"""

import argparse
import json
import pathlib
import sys
from datetime import datetime

CONTEXT_WINDOW = 200_000

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
:root{{--bg:#0f1117;--s1:#1a1d27;--s2:#22263a;--s3:#2a2f47;--border:#2d3147;
  --accent:#7c6af7;--teal:#56cfb2;--orange:#f7a35c;--pink:#f06292;
  --green:#4caf82;--yellow:#f0c060;--red:#f06060;--text:#e8eaf6;--muted:#8b92b8;--r:10px}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;font-size:14px}}
.hdr{{background:var(--s1);border-bottom:1px solid var(--border);padding:16px 28px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:100}}
.logo{{width:36px;height:36px;background:linear-gradient(135deg,#7c6af7,#56cfb2);border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:18px}}
.hdr-left{{display:flex;align-items:center;gap:12px}}
.hdr h1{{font-size:16px;font-weight:700}}
.hdr .sub{{font-size:11px;color:var(--muted);margin-top:1px}}
.badge{{background:var(--s2);border:1px solid var(--border);border-radius:20px;padding:4px 12px;font-size:11px;color:var(--muted)}}
.filters{{background:var(--s1);border-bottom:1px solid var(--border);padding:10px 28px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
.fl{{font-size:11px;color:var(--muted)}}
select,button{{background:var(--s2);color:var(--text);border:1px solid var(--border);border-radius:6px;padding:5px 11px;font-size:12px;cursor:pointer}}
button.act{{background:var(--accent);border-color:var(--accent)}}
.sep{{width:1px;height:18px;background:var(--border)}}
.main{{padding:22px 28px;max-width:1500px;margin:0 auto}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:22px}}
.kpi{{background:var(--s1);border:1px solid var(--border);border-radius:var(--r);padding:15px 17px;position:relative;overflow:hidden}}
.kpi::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px;border-radius:var(--r) var(--r) 0 0}}
.kpi.v1::before{{background:var(--accent)}} .kpi.v2::before{{background:var(--teal)}}
.kpi.v3::before{{background:var(--orange)}} .kpi.v4::before{{background:var(--pink)}}
.kpi.v5::before{{background:var(--green)}} .kpi.v6::before{{background:var(--yellow)}}
.kl{{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin-bottom:6px}}
.kv{{font-size:24px;font-weight:700;line-height:1}}
.ks{{font-size:11px;color:var(--muted);margin-top:4px}}
.kb{{display:inline-block;font-size:10px;padding:2px 7px;border-radius:20px;margin-top:5px;font-weight:600}}
.bg{{background:rgba(76,175,130,.18);color:var(--green)}} .by{{background:rgba(240,192,96,.18);color:var(--yellow)}} .br{{background:rgba(240,96,96,.18);color:var(--red)}}
.g2{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}}
.g21{{display:grid;grid-template-columns:2fr 1fr;gap:16px;margin-bottom:16px}}
@media(max-width:900px){{.g2,.g21{{grid-template-columns:1fr}}}}
.card{{background:var(--s1);border:1px solid var(--border);border-radius:var(--r);padding:18px}}
.ch{{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px}}
.ct{{font-size:13px;font-weight:600}} .ci{{font-size:11px;color:var(--muted)}}
.hz{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}}
.hz-card{{background:var(--s2);border-radius:8px;padding:11px;text-align:center}}
.hz-pct{{font-size:20px;font-weight:700}}
.hz-lbl{{font-size:10px;color:var(--muted);margin-top:3px}}
.cg .hz-pct{{color:var(--green)}} .cy .hz-pct{{color:var(--yellow)}} .cr .hz-pct{{color:var(--red)}}
.insights{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-bottom:16px}}
.ins{{background:var(--s1);border:1px solid var(--border);border-radius:var(--r);padding:15px 17px;display:flex;gap:12px}}
.ins-ico{{font-size:24px;flex-shrink:0}}
.ins-num{{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--accent);margin-bottom:3px}}
.ins-title{{font-size:12px;font-weight:700;margin-bottom:4px}}
.ins-body{{font-size:11px;color:var(--muted);line-height:1.5}}
.ins-act{{margin-top:8px;padding:7px 10px;background:var(--s2);border-radius:5px;font-size:11px;border-left:3px solid var(--accent)}}
.tw{{overflow-x:auto;max-height:320px;overflow-y:auto}}
.tw::-webkit-scrollbar{{width:4px}} .tw::-webkit-scrollbar-thumb{{background:var(--border);border-radius:2px}}
table{{width:100%;border-collapse:collapse;font-size:12px}}
th{{font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);padding:7px 10px;border-bottom:1px solid var(--border);text-align:left}}
td{{padding:7px 10px;border-bottom:1px solid rgba(45,49,71,.4)}}
tr:hover td{{background:rgba(124,106,247,.04)}}
.mbar{{display:flex;align-items:center;gap:6px}}
.mb{{height:5px;border-radius:3px;min-width:3px}}
.footer{{text-align:center;padding:20px;font-size:11px;color:var(--muted)}}
</style>
</head>
<body>
<div class="hdr">
  <div class="hdr-left">
    <div class="logo">⚡</div>
    <div><div class="hdr h1" style="font-size:16px;font-weight:700">{title}</div>
    <div class="sub" id="subline"></div></div>
  </div>
  <div class="badge" id="badgeInfo"></div>
</div>
<div class="filters">
  <span class="fl">Period:</span>
  <button class="act" onclick="setRange('7d',this)">7 Days</button>
  <button onclick="setRange('3d',this)">3 Days</button>
  <button onclick="setRange('1d',this)">Today</button>
  <span class="sep"></span>
  <span class="fl">View:</span>
  <button id="btnTok" class="act" onclick="setView('tokens',this)">Tokens</button>
  <button id="btnPct" onclick="setView('percent',this)">% Fill</button>
  <span class="sep"></span>
  <span class="fl">Generated:</span>
  <span id="genTime" style="font-size:11px;color:var(--muted)"></span>
</div>
<div class="main">
  <div class="kpis" id="kpis"></div>
  <div class="g21">
    <div class="card"><div class="ch"><span class="ct">📈 Context Window Fill — Over Time</span><span class="ci" id="ctxHint"></span></div><canvas id="ctxChart" height="120"></canvas></div>
    <div class="card"><div class="ch"><span class="ct">🔧 Tool Usage</span></div><canvas id="toolChart" height="120"></canvas></div>
  </div>
  <div class="g2">
    <div class="card"><div class="ch"><span class="ct">🪙 Token Composition per Turn</span><span class="ci">Input · Cache Read · Cache Create · Output</span></div><canvas id="tokChart" height="110"></canvas></div>
    <div class="card"><div class="ch"><span class="ct">⚡ Cache Efficiency</span><span class="ci">Hit rate over time</span></div><canvas id="cacheChart" height="110"></canvas></div>
  </div>
  <div class="card" style="margin-bottom:16px">
    <div class="ch"><span class="ct">🏥 Context Health Breakdown</span><span class="ci" id="peakHint"></span></div>
    <div id="hbar"></div>
    <div class="hz" id="hzones"></div>
  </div>
  <div class="insights" id="insightsGrid"></div>
  <div class="card">
    <div class="ch"><span class="ct">📋 Turn-by-Turn Log</span><span class="ci" id="tableHint"></span></div>
    <div class="tw"><table><thead><tr><th>#</th><th>Time</th><th>Context Used</th><th>% Fill</th><th>Health</th><th>Cache Read</th><th>Output</th><th>Model</th></tr></thead><tbody id="tbody"></tbody></table></div>
  </div>
</div>
<div class="footer">Claude Code Context Health Dashboard · Generated {generated} · Data from ~/.claude/projects</div>
<script>
const DATA={data_placeholder};
const CW=200000;
const fmt=n=>n>=1e6?(n/1e6).toFixed(1)+'M':n>=1e3?(n/1e3).toFixed(1)+'k':String(n);
const fmtP=p=>p.toFixed(1)+'%';
function hc(p){{return p<60?{{col:'var(--green)',cls:'cg',badge:'bg',lbl:'Healthy'}}:p<80?{{col:'var(--yellow)',cls:'cy',badge:'by',lbl:'Moderate'}}:{{col:'var(--red)',cls:'cr',badge:'br',lbl:'High'}}}}
function fmtTs(ts){{const d=new Date(ts);return d.toLocaleDateString('en-US',{{month:'short',day:'numeric'}})+' '+d.toLocaleTimeString('en-US',{{hour:'2-digit',minute:'2-digit',hour12:true}})}}

let view='tokens',range='7d';
let ctxCI=null,tokCI=null,cacheCI=null,toolCI=null;

function filtered(){{
  const now=new Date('2026-03-13T00:00:00Z');
  const days={{7:7,3:3,1:1}}[range]||7;
  const cut=now.getTime()-days*86400000;
  return (DATA.turns||[]).filter(t=>new Date(t.ts).getTime()>=cut);
}}

function render(){{
  const turns=filtered();
  if(!turns.length)return;
  renderKPIs(turns);
  renderCtx(turns);
  renderTok(turns);
  renderCache(turns);
  renderTool();
  renderHealth(turns);
  renderInsights();
  renderTable(turns);
}}

function renderKPIs(turns){{
  const s=DATA.summary||{{}};
  const peak=turns.reduce((a,b)=>a.total_context>b.total_context?a:b,turns[0]);
  const avgCtx=Math.round(turns.reduce((a,t)=>a+t.total_context,0)/turns.length);
  const totalOut=turns.reduce((a,t)=>a+t.output,0);
  const cr=turns.reduce((a,t)=>a+t.cache_read,0);
  const cc=turns.reduce((a,t)=>a+t.cache_create,0);
  const hr=((cr/(cr+cc))*100).toFixed(1);
  const h=hc(peak.context_pct);
  const ah=hc(avgCtx/CW*100);
  const cards=[
    {{l:'Total Turns',v:turns.length.toLocaleString(),s:'API calls',c:'v1',b:null}},
    {{l:'Peak Context',v:fmtP(peak.context_pct),s:fmt(peak.total_context)+' tokens',c:h.cls.replace('c','v').replace('g','5').replace('y','6').replace('r','4'),b:{{cls:h.badge,t:h.lbl}}}},
    {{l:'Avg Context Fill',v:fmtP(avgCtx/CW*100),s:fmt(avgCtx)+' avg/turn',c:'v3',b:null}},
    {{l:'Output Tokens',v:fmt(totalOut),s:'Generated',c:'v2',b:null}},
    {{l:'Cache Hit Rate',v:hr+'%',s:fmt(cr)+' from cache',c:'v5',b:{{cls:'bg',t:'↓ Cost'}}}},
    {{l:'Context Window',v:'200k',s:'claude-sonnet-4-6',c:'v6',b:null}},
  ];
  document.getElementById('kpis').innerHTML=cards.map(c=>`<div class="kpi ${{c.c}}"><div class="kl">${{c.l}}</div><div class="kv">${{c.v}}</div><div class="ks">${{c.s}}</div>${{c.b?`<span class="kb ${{c.b.cls}}">${{c.b.t}}</span>`:''}}</div>`).join('');
}}

function renderCtx(turns){{
  const hm={{}};
  turns.forEach(t=>{{const h=t.ts.slice(0,13);if(!hm[h]||t.total_context>hm[h])hm[h]=t.total_context;}});
  const lbls=Object.keys(hm).sort();
  const vals=lbls.map(l=>hm[l]);
  const disp=view==='percent'?vals.map(v=>+(v/CW*100).toFixed(1)):vals;
  const cols=disp.map(v=>v>=(view==='percent'?80:CW*.8)?'#f06060':v>=(view==='percent'?60:CW*.6)?'#f0c060':'#4caf82');
  const pl=lbls.map(l=>{{const d=new Date(l+':00:00Z');return d.toLocaleDateString('en-US',{{month:'short',day:'numeric'}})+' '+d.toLocaleTimeString('en-US',{{hour:'2-digit',hour12:true}})}});
  if(ctxCI)ctxCI.destroy();
  ctxCI=new Chart(document.getElementById('ctxChart').getContext('2d'),{{type:'bar',data:{{labels:pl,datasets:[{{label:view==='percent'?'Context %':'Tokens',data:disp,backgroundColor:cols,borderRadius:4,borderSkipped:false}}]}},options:{{responsive:true,plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:c=>view==='percent'?c.raw+'% of 200k':fmt(c.raw)+' tokens ('++(c.raw/CW*100).toFixed(0)+'%)'}}}}}},scales:{{x:{{grid:{{color:'rgba(255,255,255,.04)'}},ticks:{{color:'#8b92b8',font:{{size:10}}}}}},y:{{max:view==='percent'?100:CW,grid:{{color:'rgba(255,255,255,.04)'}},ticks:{{color:'#8b92b8',font:{{size:10}},callback:v=>view==='percent'?v+'%':fmt(v)}}}}}}}}}})}};
  document.getElementById('ctxHint').textContent='Max fill per hour · 200k limit';
}}

function renderTool(){{
  const t=DATA.tools||{{}};
  const pairs=Object.entries(t).sort((a,b)=>b[1]-a[1]).slice(0,10);
  if(toolCI)toolCI.destroy();
  const pal=['#7c6af7','#56cfb2','#f7a35c','#f06292','#4caf82','#f0c060','#64b5f6','#ba68c8','#4db6ac','#ff8a65'];
  toolCI=new Chart(document.getElementById('toolChart').getContext('2d'),{{type:'doughnut',data:{{labels:pairs.map(p=>p[0]),datasets:[{{data:pairs.map(p=>p[1]),backgroundColor:pal.slice(0,pairs.length),borderWidth:0}}]}},options:{{responsive:true,plugins:{{legend:{{position:'right',labels:{{color:'#8b92b8',font:{{size:10}},padding:6,boxWidth:10}}}}}},cutout:'58%'}}}});
}}

function renderTok(turns){{
  const step=Math.max(1,Math.floor(turns.length/55));
  const s=turns.filter((_,i)=>i%step===0);
  const lbls=s.map(t=>{{const d=new Date(t.ts);return d.toLocaleDateString('en-US',{{month:'short',day:'numeric'}})+' '+d.toLocaleTimeString('en-US',{{hour:'2-digit',minute:'2-digit',hour12:true}})}});
  if(tokCI)tokCI.destroy();
  tokCI=new Chart(document.getElementById('tokChart').getContext('2d'),{{type:'bar',data:{{labels:lbls,datasets:[
    {{label:'Cache Read',data:s.map(t=>t.cache_read),backgroundColor:'rgba(86,207,178,.7)',stack:'c',borderRadius:0}},
    {{label:'Cache Create',data:s.map(t=>t.cache_create),backgroundColor:'rgba(124,106,247,.7)',stack:'c',borderRadius:0}},
    {{label:'Input',data:s.map(t=>t.input),backgroundColor:'rgba(247,163,92,.7)',stack:'c',borderRadius:0}},
    {{label:'Output',data:s.map(t=>t.output),backgroundColor:'rgba(240,98,146,.5)',stack:'o',borderRadius:2}},
  ]}},options:{{responsive:true,plugins:{{legend:{{labels:{{color:'#8b92b8',font:{{size:10}},boxWidth:10}}}},tooltip:{{callbacks:{{label:c=>` ${{c.dataset.label}}: ${{fmt(c.raw)}}`}}}}}},scales:{{x:{{stacked:true,grid:{{display:false}},ticks:{{color:'#8b92b8',font:{{size:9}},maxTicksLimit:8,maxRotation:30}}}},y:{{stacked:true,grid:{{color:'rgba(255,255,255,.04)'}},ticks:{{color:'#8b92b8',font:{{size:10}},callback:v=>fmt(v)}}}}}}}}}});
}}

function renderCache(turns){{
  const step=Math.max(1,Math.floor(turns.length/40));
  const s=turns.filter((_,i)=>i%step===0);
  const lbls=s.map(t=>new Date(t.ts).toLocaleDateString('en-US',{{month:'short',day:'numeric'}}));
  const rates=s.map(t=>{{const tot=t.cache_read+t.cache_create;return tot>0?+(t.cache_read/tot*100).toFixed(1):0}});
  if(cacheCI)cacheCI.destroy();
  const ctx2=document.getElementById('cacheChart').getContext('2d');
  const g=ctx2.createLinearGradient(0,0,0,200);g.addColorStop(0,'rgba(86,207,178,.35)');g.addColorStop(1,'rgba(86,207,178,0)');
  cacheCI=new Chart(ctx2,{{type:'line',data:{{labels:lbls,datasets:[{{label:'Cache Hit %',data:rates,borderColor:'#56cfb2',backgroundColor:g,borderWidth:2,fill:true,tension:.4,pointRadius:0,pointHoverRadius:4}}]}},options:{{responsive:true,plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:c=>` Hit rate: ${{c.raw}}%`}}}}}},scales:{{x:{{grid:{{display:false}},ticks:{{color:'#8b92b8',font:{{size:10}},maxTicksLimit:6}}}},y:{{min:0,max:100,grid:{{color:'rgba(255,255,255,.04)'}},ticks:{{color:'#8b92b8',font:{{size:10}},callback:v=>v+'%'}}}}}}}}}});
}}

function renderHealth(turns){{
  const peak=turns.reduce((a,b)=>a.total_context>b.total_context?a:b,turns[0]);
  document.getElementById('peakHint').textContent=`Peak: ${{peak.context_pct}}% (${{fmt(peak.total_context)}} tokens)`;
  const g=turns.filter(t=>t.context_pct<60).length;
  const y=turns.filter(t=>t.context_pct>=60&&t.context_pct<80).length;
  const r=turns.filter(t=>t.context_pct>=80).length;
  const tot=turns.length;
  document.getElementById('hbar').innerHTML=`<div style="display:flex;gap:3px;margin:6px 0 4px"><div style="height:13px;flex:${{g}};background:var(--green);border-radius:6px 0 0 6px;min-width:${{g?4:0}}px;opacity:.85"></div><div style="height:13px;flex:${{y}};background:var(--yellow);min-width:${{y?4:0}}px;opacity:.85"></div><div style="height:13px;flex:${{r}};background:var(--red);border-radius:0 6px 6px 0;min-width:${{r?4:0}}px;opacity:.85"></div></div><div style="display:flex;justify-content:space-between;font-size:10px;color:var(--muted)"><span>0%</span><span style="color:var(--yellow)">60%</span><span style="color:var(--red)">80%</span><span>100%</span></div>`;
  document.getElementById('hzones').innerHTML=`
    <div class="hz-card cg"><div class="hz-pct">${{(g/tot*100).toFixed(0)}}%</div><div class="hz-lbl">🟢 Healthy<br>0–60% · ${{g}} turns</div></div>
    <div class="hz-card cy"><div class="hz-pct">${{(y/tot*100).toFixed(0)}}%</div><div class="hz-lbl">🟡 Moderate<br>60–80% · ${{y}} turns</div></div>
    <div class="hz-card cr"><div class="hz-pct">${{(r/tot*100).toFixed(0)}}%</div><div class="hz-lbl">🔴 High<br>80%+ · ${{r}} turns</div></div>`;
}}

function renderInsights(){{
  const ins=DATA.insights||[];
  document.getElementById('insightsGrid').innerHTML=ins.map((ins,i)=>`
    <div class="ins"><div class="ins-ico">${{ins.icon}}</div>
    <div><div class="ins-num">INSIGHT 0${{i+1}}</div>
    <div class="ins-title">${{ins.title}}</div>
    <div class="ins-body">${{ins.body}}</div>
    <div class="ins-act"><strong>Action:</strong> ${{ins.action}}</div>
    </div></div>`).join('');
}}

function renderTable(turns){{
  const step=Math.max(1,Math.floor(turns.length/90));
  const shown=turns.filter((_,i)=>i%step===0||i===turns.length-1);
  document.getElementById('tableHint').textContent=`Showing ${{shown.length}} of ${{turns.length}} turns (sampled)`;
  document.getElementById('tbody').innerHTML=shown.map(t=>{{
    const h=hc(t.context_pct);
    const bw=Math.max(4,Math.round(t.context_pct*.7));
    return `<tr><td style="color:var(--muted)">${{t.turn}}</td><td style="white-space:nowrap;color:var(--muted);font-size:11px">${{fmtTs(t.ts)}}</td><td>${{fmt(t.total_context)}}</td>
    <td><div class="mbar"><div class="mb" style="width:${{bw}}px;background:${{h.col}}"></div><span style="color:${{h.col}};font-weight:600">${{t.context_pct}}%</span></div></td>
    <td><span class="kb ${{h.badge}}">${{h.lbl}}</span></td><td style="color:var(--teal)">${{fmt(t.cache_read)}}</td>
    <td style="color:var(--orange)">${{fmt(t.output)}}</td><td style="font-size:10px;color:var(--muted)">${{t.model}}</td></tr>`;
  }}).join('');
}}

function setRange(r,btn){{range=r;document.querySelectorAll('.filters button').forEach(b=>b.classList.remove('act'));document.getElementById('btnTok').classList.add('act');btn.classList.add('act');render();}}
function setView(v,btn){{view=v;document.getElementById('btnTok').classList.toggle('act',v==='tokens');document.getElementById('btnPct').classList.toggle('act',v==='percent');renderCtx(filtered());}}

// Init
const s=DATA.summary||{{}};
document.getElementById('subline').textContent=s.project||'Claude Code Session';
document.getElementById('badgeInfo').textContent=`⚡ ${{(s.total_turns||0).toLocaleString()}} turns · ${{s.cache_hit_rate||0}}% cache hit · peak ${{s.peak_context_pct||0}}%`;
document.getElementById('genTime').textContent='{generated}';
render();
</script>
</body>
</html>"""


def generate(data: dict, output: str, title: str = "Claude Code Context Health", mode: str = "dashboard"):
    generated = datetime.now().strftime("%b %d, %Y %H:%M")
    data_json = json.dumps(data)
    html = DASHBOARD_HTML.format(
        title=title,
        generated=generated,
        data_placeholder=data_json,
    )
    out = pathlib.Path(output)
    out.write_text(html, encoding="utf-8")
    size_kb = out.stat().st_size // 1024
    print(f"✓ Dashboard written → {out}  ({size_kb} KB)")
    return out


def main():
    ap = argparse.ArgumentParser(description="Generate Claude Code context health dashboard")
    ap.add_argument("--data",   required=True, help="Path to session_data.json from extract_data.py")
    ap.add_argument("--output", required=True, help="Output HTML path")
    ap.add_argument("--title",  default="Claude Code — Context Health Dashboard")
    ap.add_argument("--mode",   default="dashboard", choices=["dashboard", "drilldown"])
    args = ap.parse_args()

    data_path = pathlib.Path(args.data)
    if not data_path.exists():
        print(f"ERROR: data file not found: {args.data}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(data_path.read_text())
    generate(data, args.output, args.title, args.mode)


if __name__ == "__main__":
    main()
