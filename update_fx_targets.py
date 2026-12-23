import os, re

lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)

# 1. Verhoog versie naar v3.3.0 in app.py en build.py
for fname, old_v, new_v in (("app.py", "v3.2.2", "v3.3.0"), ("app.py", "v3.2.1", "v3.3.0"), ("build.py", "3, 2, 2, 0", "3, 3, 0, 0"), ("build.py", "3.2.2", "3.3.0")):
    if os.path.exists(fname):
        open(fname, "w", encoding="utf-8").write(open(fname, encoding="utf-8").read().replace(old_v, new_v))

u = open("ui.html", encoding="utf-8").read()

# 2. Vervang het #fx paneel door een versie met een inklapbaar archief per FX-paneel
fx_tag = f'{lt}div id="fx" class="panel"{gt}'
start_idx = u.find(fx_tag)
assert start_idx != -1, "id=fx niet gevonden in ui.html"

pos = start_idx + len(fx_tag)
depth = 1
while depth > 0 and pos < len(u):
    nxt_open = u.find(f"{lt}div", pos)
    nxt_close = u.find(f"{lt}{sl}div{gt}", pos)
    if nxt_close == -1:
        break
    if nxt_open != -1 and nxt_open < nxt_close:
        depth += 1
        pos = nxt_open + 4
    else:
        depth -= 1
        pos = nxt_close + 6

drum = "\U0001f941"
new_fx_panel = nl.join((
    f'{lt}div id="fx" class="panel"{gt}',
    f'{lt}div class="card row" style="margin-top:0;border-color:#38bdf855"{gt}',
    f'{lt}button class="blue" onpointerdown="tapBpm()"{gt}{drum} BPM Touch (Tap){lt}{sl}button{gt}',
    f'{lt}span class="bpm-dot" style="width:18px;height:18px;border-radius:50%;background:#1e293b;border:1px solid #38bdf8;transition:transform 0.06s,background 0.06s"{gt}{lt}{sl}span{gt}',
    f'{lt}strong class="bpm-val" style="color:#38bdf8;min-width:74px"{gt}120 BPM{lt}{sl}strong{gt}',
    f'{lt}button onclick="adjBpm(-1,1)"{gt}-1{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(1,1)"{gt}+1{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(0,0.5)"{gt}1/2x{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(0,2)"{gt}2x{lt}{sl}button{gt}',
    f'{lt}button class="fx-btn bpm-sync-btn" onclick="toggleBpmFx()"{gt}{drum} Sync FX op BPM: OFF{lt}{sl}button{gt}',
    f'{lt}button class="bo" style="margin-left:auto" onclick="stopAllFx()"{gt}⏹ Stop Alle FX{lt}{sl}button{gt}',
    f'{lt}{sl}div{gt}',
    f'{lt}div class="fx-grid"{gt}',
    f'{lt}div class="card" style="border-color:#0284c788"{gt}',
    f'{lt}div class="row" style="margin-top:0;justify-content:space-between"{gt}{lt}strong style="color:#38bdf8"{gt}🎨 COLOR FX{lt}{sl}strong{gt}{lt}button id="cfxTgl" class="fx-btn" style="padding:4px 9px;font-size:12px" onclick="toggleFxDrawer(\'c\')"{gt}📁 Doel: Alle Lampen{lt}{sl}button{gt}{lt}{sl}div{gt}',
    f'{lt}div id="cfxBox" class="row" style="display:none;background:#111622;padding:8px;border-radius:8px;border:1px solid #334155"{gt}{lt}{sl}div{gt}',
    f'{lt}div id="cfxBtns" class="row"{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Speed{lt}{sl}span{gt}{lt}input type="range" class="rng" id="cfxSpd" min="1" max="100" value="40" oninput="fxState.cSpeed=+this.value"{gt}{lt}span id="cfxSpdV" style="width:32px"{gt}40{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Spread{lt}{sl}span{gt}{lt}input type="range" class="rng" id="cfxSpr" min="0" max="100" value="60" oninput="fxState.cSpread=+this.value"{gt}{lt}span id="cfxSprV" style="width:32px"{gt}60{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span{gt}Kleur 1:{lt}{sl}span{gt}{lt}input type="color" class="clr" id="cfxCol1" value="#ff0055" oninput="fxState.c1=this.value"{gt}{lt}span{gt}Kleur 2:{lt}{sl}span{gt}{lt}input type="color" class="clr" id="cfxCol2" value="#00ccff" oninput="fxState.c2=this.value"{gt}{lt}{sl}div{gt}',
    f'{lt}{sl}div{gt}',
    f'{lt}div class="card" style="border-color:#9333ea88"{gt}',
    f'{lt}div class="row" style="margin-top:0;justify-content:space-between"{gt}{lt}strong style="color:#c084fc"{gt}🔄 MOVE FX{lt}{sl}strong{gt}{lt}button id="mfxTgl" class="fx-btn" style="padding:4px 9px;font-size:12px" onclick="toggleFxDrawer(\'m\')"{gt}📁 Doel: Alle Lampen{lt}{sl}button{gt}{lt}{sl}div{gt}',
    f'{lt}div id="mfxBox" class="row" style="display:none;background:#111622;padding:8px;border-radius:8px;border:1px solid #334155"{gt}{lt}{sl}div{gt}',
    f'{lt}div id="mfxBtns" class="row"{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Speed{lt}{sl}span{gt}{lt}input type="range" class="rng" id="mfxSpd" min="1" max="100" value="35" oninput="fxState.mSpeed=+this.value"{gt}{lt}span id="mfxSpdV" style="width:32px"{gt}35{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Size{lt}{sl}span{gt}{lt}input type="range" class="rng" id="mfxSize" min="5" max="100" value="65" oninput="fxState.mSize=+this.value"{gt}{lt}span id="mfxSizeV" style="width:32px"{gt}65{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Fan / Phase{lt}{sl}span{gt}{lt}input type="range" class="rng" id="mfxFan" min="0" max="100" value="50" oninput="fxState.mFan=+this.value"{gt}{lt}span id="mfxFanV" style="width:32px"{gt}50{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}{sl}div{gt}',
    f'{lt}div class="card" style="border-color:#16a34a88"{gt}',
    f'{lt}div class="row" style="margin-top:0;justify-content:space-between"{gt}{lt}strong style="color:#4ade80"{gt}🔦 BEAM FX{lt}{sl}strong{gt}{lt}button id="bfxTgl" class="fx-btn" style="padding:4px 9px;font-size:12px" onclick="toggleFxDrawer(\'b\')"{gt}📁 Doel: Alle Lampen{lt}{sl}button{gt}{lt}{sl}div{gt}',
    f'{lt}div id="bfxBox" class="row" style="display:none;background:#111622;padding:8px;border-radius:8px;border:1px solid #334155"{gt}{lt}{sl}div{gt}',
    f'{lt}div id="bfxBtns" class="row"{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Speed{lt}{sl}span{gt}{lt}input type="range" class="rng" id="bfxSpd" min="1" max="100" value="45" oninput="fxState.bSpeed=+this.value"{gt}{lt}span id="bfxSpdV" style="width:32px"{gt}45{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Spread{lt}{sl}span{gt}{lt}input type="range" class="rng" id="bfxSpr" min="0" max="100" value="60" oninput="fxState.bSpread=+this.value"{gt}{lt}span id="bfxSprV" style="width:32px"{gt}60{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}{sl}div{gt}',
    f'{lt}{sl}div{gt}{lt}{sl}div{gt}'
))

u = u[:start_idx] + new_fx_panel + u[pos:]
new_fx_engine_js = nl.join((
    'let fxState={cType:"off",cSpeed:40,cSpread:60,c1:"#ff0055",c2:"#00ccff",cPick:new Set(),cOpen:false,mType:"off",mSpeed:35,mSize:65,mFan:50,mPick:new Set(),mOpen:false,bType:"off",bSpeed:45,bSpread:60,bPick:new Set(),bOpen:false,t:0};',
    'const CFX_TYPES=new Array(new Array("off","Off"),new Array("rainbow","🌈 Rainbow Wave"),new Array("chase","⚡ Left-Right Chase"),new Array("center","💥 Center-Out"),new Array("swap","🔁 2-Color Swap"),new Array("sparkle","✨ Strobe Sparkle"));',
    'const MFX_TYPES=new Array(new Array("off","Off"),new Array("circle","⭕ Circle"),new Array("fig8","♾️ Figure 8"),new Array("pan","↔️ Pan Sweep"),new Array("tilt","↕️ Tilt Wave"),new Array("random","🎲 Random / Motor"));',
    'const BFX_TYPES=new Array(new Array("off","Off"),new Array("pulse","🌊 Wave Pulse"),new Array("chase","⚡ Step Chase"),new Array("center","💥 Center-Out"),new Array("alt","🔀 Odd / Even"),new Array("twinkle","✨ Twinkle"),new Array("strobe","🌩️ Strobe Burst"));',
    'function hexRgb(h){return new Array(parseInt(h.substr(1,2),16),parseInt(h.substr(3,2),16),parseInt(h.substr(5,2),16));}',
    'function hslRgb(h,s,l){const c=(1-Math.abs(2*l-1))*s,x=c*(1-Math.abs((h/60)%2-1)),m=l-c/2;let r=0,g=0,b=0;if(h<60){r=c;g=x;}else if(h<120){r=x;g=c;}else if(h<180){g=c;b=x;}else if(h<240){g=x;b=c;}else if(h<300){r=x;b=c;}else{r=c;b=x;}return new Array(Math.round((r+m)*255),Math.round((g+m)*255),Math.round((b+m)*255));}',
    'function ensurePositions(){let changed=false;data.fixtures.forEach((f,i)=>{if(typeof f.x!=="number"||typeof f.y!=="number"){const cnt=Math.max(1,data.fixtures.length);f.x=Number(((i+1)/(cnt+1)).toFixed(3));f.y=0.45;changed=true;}});if(changed)save();}',
    'function autoLayout(mode){const cnt=Math.max(1,data.fixtures.length);data.fixtures.forEach((f,i)=>{const p=(i+0.5)/cnt;if(mode==="line"){f.x=Number((0.12+p*0.76).toFixed(3));f.y=0.45;}else if(mode==="arc"){f.x=Number((0.12+p*0.76).toFixed(3));f.y=Number((0.25+Math.sin(p*Math.PI)*0.45).toFixed(3));}else{const cx=new Array(0.15,0.85,0.15,0.85),cy=new Array(0.22,0.22,0.78,0.78);f.x=cx.at(i%4);f.y=cy.at(i%4);}});save();renderStage();}',
    'function renderStage(){ensurePositions();stageArena.replaceChildren(mk("span","arena-lbl","VOORKANT PODIUM / PUBLIEK"));data.fixtures.forEach((f,fi)=>{const nd=mk("div","fnode",f.name);nd.id="stnode-"+fi;nd.style.left=(f.x*100)+"%";nd.style.top=(f.y*100)+"%";nd.onpointerdown=ev=>{nd.setPointerCapture(ev.pointerId);const rect=stageArena.getBoundingClientRect();nd.onpointermove=mv=>{f.x=Number(Math.max(0.06,Math.min(0.94,(mv.clientX-rect.left)/rect.width)).toFixed(3));f.y=Number(Math.max(0.10,Math.min(0.90,(mv.clientY-rect.top)/rect.height)).toFixed(3));nd.style.left=(f.x*100)+"%";nd.style.top=(f.y*100)+"%";};nd.onpointerup=()=>{nd.onpointermove=null;save();};};stageArena.append(nd);});updateSwatches();}',
    'function toggleFxDrawer(k){if(k==="c")fxState.cOpen=!fxState.cOpen;else if(k==="m")fxState.mOpen=!fxState.mOpen;else fxState.bOpen=!fxState.bOpen;renderFxTargets();}',
    'function toggleFxPick(k,val){const s=k==="c"?fxState.cPick:(k==="m"?fxState.mPick:fxState.bPick);if(s.has(val))s.delete(val);else s.add(val);renderFxTargets();}',
    'function fillFxDrawer(k,boxId,tglId){const box=document.getElementById(boxId),tgl=document.getElementById(tglId);if(!box||!tgl)return;const s=k==="c"?fxState.cPick:(k==="m"?fxState.mPick:fxState.bPick),op=k==="c"?fxState.cOpen:(k==="m"?fxState.mOpen:fxState.bOpen);box.style.display=op?"flex":"none";const icon=op?"📂":"📁";tgl.textContent=s.size===0?(icon+" Doel: Alle Lampen"):(icon+" Doel: "+s.size+" gekozen");const items=new Array();data.groups.forEach((g,gi)=>{const key="grp:"+gi,lbl=mk("label","chk-pill"),cb=mk("input");lbl.style.padding="3px 8px";lbl.style.fontSize="12px";cb.type="checkbox";cb.checked=s.has(key);cb.onchange=()=>toggleFxPick(k,key);lbl.append(cb,document.createTextNode("👥 "+g.name));items.push(lbl);});data.fixtures.forEach((f,fi)=>{const key="fix:"+fi,lbl=mk("label","chk-pill"),cb=mk("input");lbl.style.padding="3px 8px";lbl.style.fontSize="12px";cb.type="checkbox";cb.checked=s.has(key);cb.onchange=()=>toggleFxPick(k,key);lbl.append(cb,document.createTextNode("💡 "+f.name));items.push(lbl);});box.replaceChildren(...items);}',
    'function renderFxTargets(){fillFxDrawer("c","cfxBox","cfxTgl");fillFxDrawer("m","mfxBox","mfxTgl");fillFxDrawer("b","bfxBox","bfxTgl");cfxBtns.replaceChildren(...CFX_TYPES.map(pair=>{const b=mk("button","fx-btn"+(fxState.cType===pair.at(0)?" active":""),pair.at(1));b.onclick=()=>{fxState.cType=pair.at(0);renderFxTargets();};return b;}));mfxBtns.replaceChildren(...MFX_TYPES.map(pair=>{const b=mk("button","fx-btn mfx-btn"+(fxState.mType===pair.at(0)?" active":""),pair.at(1));b.onclick=()=>{fxState.mType=pair.at(0);renderFxTargets();};return b;}));bfxBtns.replaceChildren(...BFX_TYPES.map(pair=>{const b=mk("button","fx-btn bfx-btn"+(fxState.bType===pair.at(0)?" active":""),pair.at(1));b.onclick=()=>{fxState.bType=pair.at(0);renderFxTargets();};return b;}));}',
    'function stopAllFx(){fxState.cType="off";fxState.mType="off";fxState.bType="off";renderFxTargets();}',
    'function getEngineFixtures(pickSet){if(!pickSet||pickSet.size===0)return data.fixtures.map((x,i)=>i);const res=new Set();pickSet.forEach(item=>{if(item.startsWith("grp:")){const g=data.groups.at(+item.split(":").at(1));if(g)g.members.forEach(fi=>res.add(fi));}else if(item.startsWith("fix:")){const fi=+item.split(":").at(1);if(data.fixtures.at(fi))res.add(fi);}});return Array.from(res);}',
    'setInterval(()=>{cfxSpdV.textContent=fxState.cSpeed;cfxSprV.textContent=fxState.cSpread;mfxSpdV.textContent=fxState.mSpeed;mfxSizeV.textContent=fxState.mSize;mfxFanV.textContent=fxState.mFan;bfxSpdV.textContent=fxState.bSpeed;bfxSprV.textContent=fxState.bSpread;if(fxState.cType==="off"&&fxState.mType==="off"&&fxState.bType==="off")return;if(bpmFxSync){fxState.t=((performance.now()-bpmAnchor)/(60000/bpm))*Math.PI;}else{fxState.t+=0.05;}const lib=getLib(),cA=hexRgb(fxState.c1),cB=hexRgb(fxState.c2);if(fxState.cType!=="off"){getEngineFixtures(fxState.cPick).forEach((fi,idx)=>{const f=data.fixtures.at(fi);if(!f)return;const fx=typeof f.x==="number"?f.x:0.5,fy=typeof f.y==="number"?f.y:0.5,ph=fxState.t*(fxState.cSpeed*0.09)-(fx*(fxState.cSpread*0.08));let r=0,g=0,b=0;if(fxState.cType==="rainbow"){const rgb=hslRgb(((ph*60)%360+360)%360,1,0.5);r=rgb.at(0);g=rgb.at(1);b=rgb.at(2);}else if(fxState.cType==="chase"){const wave=Math.max(0,Math.sin(ph*2.2));r=Math.round(cA.at(0)*wave);g=Math.round(cA.at(1)*wave);b=Math.round(cA.at(2)*wave);}else if(fxState.cType==="center"){const dist=Math.hypot(fx-0.5,fy-0.5)*2,wave=0.5+0.5*Math.sin(fxState.t*(fxState.cSpeed*0.1)-dist*(fxState.cSpread*0.09));r=Math.round(cA.at(0)*wave+cB.at(0)*(1-wave));g=Math.round(cA.at(1)*wave+cB.at(1)*(1-wave));b=Math.round(cA.at(2)*wave+cB.at(2)*(1-wave));}else if(fxState.cType==="swap"){const pick=Math.sin(ph*1.8)>=0?cA:cB;r=pick.at(0);g=pick.at(1);b=pick.at(2);}else if(fxState.cType==="sparkle"){const on=Math.random()<(fxState.cSpeed/160);r=on?cA.at(0):0;g=on?cA.at(1):0;b=on?cA.at(2):0;}setFixtureColor(fi,r,g,b,false);});}if(fxState.mType!=="off"){getEngineFixtures(fxState.mPick).forEach((fi,idx)=>{const f=data.fixtures.at(fi);if(!f)return;const chs=Reflect.get(lib,f.type)||new Array(),s=f.start-1,fx=typeof f.x==="number"?f.x:0.5,mph=fxState.t*(fxState.mSpeed*0.08)-(fx*(fxState.mFan*0.06)),amp=(fxState.mSize/100)*127;let pan=128,tilt=128;if(fxState.mType==="circle"){pan=128+Math.cos(mph)*amp;tilt=128+Math.sin(mph)*amp;}else if(fxState.mType==="fig8"){pan=128+Math.sin(mph)*amp;tilt=128+Math.sin(mph*2)*amp*0.6;}else if(fxState.mType==="pan"){pan=128+Math.sin(mph)*amp;}else if(fxState.mType==="tilt"){tilt=128+Math.sin(mph)*amp;}else if(fxState.mType==="random"){pan=128+Math.sin(mph*1.7+idx)*amp;tilt=128+Math.cos(mph*1.3+idx)*amp;}if(chs.includes("Pan")){const pi=s+chs.indexOf("Pan");dmx.splice(pi,1,Math.round(pan));sync(pi);}if(chs.includes("Tilt")){const ti=s+chs.indexOf("Tilt");dmx.splice(ti,1,Math.round(tilt));sync(ti);}if(chs.includes("Motor")){const mi=s+chs.indexOf("Motor");dmx.splice(mi,1,Math.min(255,Math.round(40+fxState.mSpeed*2.1)));sync(mi);}});}if(fxState.bType!=="off"){getEngineFixtures(fxState.bPick).forEach((fi,idx)=>{const f=data.fixtures.at(fi);if(!f)return;const chs=Reflect.get(lib,f.type)||new Array(),s=f.start-1,fx=typeof f.x==="number"?f.x:0.5,fy=typeof f.y==="number"?f.y:0.5,bph=fxState.t*(fxState.bSpeed*0.11)-(fx*(fxState.bSpread*0.08));let lvl=255;if(fxState.bType==="pulse"){lvl=Math.round((0.5+0.5*Math.sin(bph*2.0))*255);}else if(fxState.bType==="chase"){lvl=Math.sin(bph*2.2)>0.45?255:0;}else if(fxState.bType==="center"){const d=Math.hypot(fx-0.5,fy-0.5)*2;lvl=Math.round((0.5+0.5*Math.sin(fxState.t*(fxState.bSpeed*0.12)-d*(fxState.bSpread*0.1)))*255);}else if(fxState.bType==="alt"){const flip=Math.sin(fxState.t*(fxState.bSpeed*0.14))>=0;lvl=((idx%2===0)===flip)?255:0;}else if(fxState.bType==="twinkle"){lvl=Math.random()<(fxState.bSpeed/150)?255:35;}else if(fxState.bType==="strobe"){lvl=Math.sin(fxState.t*(18+fxState.bSpeed*0.6))>=0?255:0;}if(chs.includes("Dimmer")){const di=s+chs.indexOf("Dimmer");dmx.splice(di,1,lvl);sync(di);}else{const scale=lvl/255;new Array("Red","Green","Blue","White").forEach(col=>{const ci=chs.indexOf(col);if(ci>=0){dmx.splice(s+ci,1,Math.round(dmx.at(s+ci)*scale));sync(s+ci);}});}});}updateSwatches();push();},55);'
))

js_s = u.find("let fxState=")
js_e = u.find("function renderEasy(){")
assert js_s != -1 and js_e != -1, "FX JS bereik niet gevonden"
u = u[:js_s] + new_fx_engine_js + nl + u[js_e:]

open("ui.html", "w", encoding="utf-8").write(u)
print("PER_PANEL_FX_ARCHIVES_OK")
