import os

lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)

# 1. Verhoog versie naar v3.2.0 in app.py en build.py voor de auto-updater
for fname, old_v, new_v in (("app.py", "v3.1.5", "v3.2.0"), ("build.py", "3, 1, 5, 0", "3, 2, 0, 0"), ("build.py", "3.1.5", "3.2.0")):
    if os.path.exists(fname):
        open(fname, "w", encoding="utf-8").write(open(fname, encoding="utf-8").read().replace(old_v, new_v))

u = open("ui.html", encoding="utf-8").read()

bpm_bar = nl.join((
    f'{lt}div class="card row" style="border-color:#38bdf855"{gt}',
    f'{lt}button id="tapBtn" class="blue" onpointerdown="tapBpm()"{gt}🥁 BPM Touch (Tap){lt}{sl}button{gt}',
    f'{lt}span id="bpmDot" style="width:18px;height:18px;border-radius:50%;background:#1e293b;border:1px solid #38bdf8;transition:transform 0.06s,background 0.06s"{gt}{lt}{sl}span{gt}',
    f'{lt}strong id="bpmVal" style="color:#38bdf8;min-width:74px"{gt}120 BPM{lt}{sl}strong{gt}',
    f'{lt}button onclick="adjBpm(-1,1)"{gt}-1{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(1,1)"{gt}+1{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(0,0.5)"{gt}½x{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(0,2)"{gt}2x{lt}{sl}button{gt}',
    f'{lt}button id="bpmFxBtn" class="fx-btn" onclick="toggleBpmFx()"{gt}🔗 Sync FX op BPM: OFF{lt}{sl}button{gt}',
    f'{lt}{sl}div{gt}'
))

fx_bpm_btn = f'{lt}button id="bpmFxBtn2" class="fx-btn" onclick="toggleBpmFx()"{gt}🥁 Sync op BPM: OFF{lt}{sl}button{gt}'
bpm_js = nl.join((
    'let bpm=120,bpmAnchor=performance.now(),tapTimes=new Array(),bpmFxSync=false,lastVisualBeat=-1;',
    'function tapBpm(){const now=performance.now();if(tapTimes.length&&now-tapTimes.at(-1)>2000)tapTimes=new Array();tapTimes.push(now);if(tapTimes.length>6)tapTimes.shift();if(tapTimes.length>=2){const span=tapTimes.at(-1)-tapTimes.at(0),avg=span/(tapTimes.length-1);bpm=Math.max(40,Math.min(240,Math.round(60000/avg)));}bpmAnchor=now;lastVisualBeat=-1;updateBpmUi();}',
    'function adjBpm(d,m){bpm=Math.max(40,Math.min(240,Math.round(bpm*m+d)));updateBpmUi();}',
    'function toggleBpmFx(){bpmFxSync=!bpmFxSync;updateBpmUi();}',
    'function updateBpmUi(){if(bpmVal)bpmVal.textContent=bpm+" BPM";new Array("bpmFxBtn","bpmFxBtn2").forEach(id=>{const b=document.getElementById(id);if(b){b.textContent="🥁 Sync op BPM: "+(bpmFxSync?"ON":"OFF");b.classList.toggle("active",bpmFxSync);}});}',
    'document.addEventListener("keydown",e=>{if(e.code==="KeyB"&&!e.repeat&&document.activeElement.tagName!=="INPUT"){tapBpm();}});',
    'setInterval(()=>{const beatMs=60000/bpm,pos=(performance.now()-bpmAnchor)/beatMs,bIdx=Math.floor(pos),frac=pos-bIdx;if(bpmDot){if(bIdx!==lastVisualBeat){lastVisualBeat=bIdx;bpmDot.style.background="#38bdf8";bpmDot.style.transform="scale(1.35)";}else if(frac>0.25){bpmDot.style.background="#1e293b";bpmDot.style.transform="scale(1)";}}},25);'
))

sc_marker = f'{lt}div class="card row"{gt}{lt}input id="scName"'
if sc_marker in u and 'id="tapBtn"' not in u:
    u = u.replace(sc_marker, bpm_bar + nl + sc_marker, 1)

stop_fx_marker = f'{lt}button class="bo" style="margin-left:auto" onclick="stopAllFx()"'
if stop_fx_marker in u and 'id="bpmFxBtn2"' not in u:
    u = u.replace(stop_fx_marker, fx_bpm_btn + nl + stop_fx_marker, 1)

if "let fxState=" in u and "function tapBpm()" not in u:
    u = u.replace("let fxState=", bpm_js + nl + "let fxState=", 1)

if "fxState.t+=0.05;" in u and "bpmFxSync" not in u:
    u = u.replace(
        "fxState.t+=0.05;",
        "if(bpmFxSync){fxState.t=((performance.now()-bpmAnchor)/(60000/bpm))*Math.PI;}else{fxState.t+=0.05;}",
        1
    )

open("ui.html", "w", encoding="utf-8").write(u)
print("BPM_TOUCH_OK")
