import os

lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)
drum = "\U0001f941"

# 1. Update versie naar v3.2.1 in app.py en build.py
for fname, pairs in (
    ("app.py", (("v3.2.0", "v3.2.1"), ("v3.1.5", "v3.2.1"))),
    ("build.py", (("3, 2, 0, 0", "3, 2, 1, 0"), ("3.2.0", "3.2.1"), ("3, 1, 5, 0", "3, 2, 1, 0"), ("3.1.5", "3.2.1")))
):
    if os.path.exists(fname):
        txt = open(fname, encoding="utf-8").read()
        for old_v, new_v in pairs:
            txt = txt.replace(old_v, new_v)
        open(fname, "w", encoding="utf-8").write(txt)

u = open("ui.html", encoding="utf-8").read()

bar = nl + "".join((
    f'{lt}div class="card row" style="border-color:#38bdf855"{gt}',
    f'{lt}button class="blue" onpointerdown="tapBpm()"{gt}{drum} BPM Touch (Tap){lt}{sl}button{gt}',
    f'{lt}span class="bpm-dot" style="width:18px;height:18px;border-radius:50%;background:#1e293b;border:1px solid #38bdf8;transition:transform 0.06s,background 0.06s"{gt}{lt}{sl}span{gt}',
    f'{lt}strong class="bpm-val" style="color:#38bdf8;min-width:74px"{gt}120 BPM{lt}{sl}strong{gt}',
    f'{lt}button onclick="adjBpm(-1,1)"{gt}-1{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(1,1)"{gt}+1{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(0,0.5)"{gt}1/2x{lt}{sl}button{gt}',
    f'{lt}button onclick="adjBpm(0,2)"{gt}2x{lt}{sl}button{gt}',
    f'{lt}button class="fx-btn bpm-sync-btn" onclick="toggleBpmFx()"{gt}{drum} Sync FX op BPM: OFF{lt}{sl}button{gt}',
    f'{lt}{sl}div{gt}'
)) + nl

# Voeg toe direct na de + Save Scene kaart
if "tapBpm()" not in u:
    idx1 = u.find("+ Save Scene")
    assert idx1 != -1, "Save Scene knop niet gevonden"
    end_div1 = u.find(f"{lt}{sl}div{gt}", idx1)
    u = u[:end_div1 + 6] + bar + u[end_div1 + 6:]

# Voeg toe direct na de Stop Alle FX kaart in Live FX
if u.count("tapBpm()") < 2:
    idx2 = u.find("Stop Alle FX")
    assert idx2 != -1, "Stop Alle FX knop niet gevonden"
    end_div2 = u.find(f"{lt}{sl}div{gt}", idx2)
    u = u[:end_div2 + 6] + bar + u[end_div2 + 6:]

bpm_js = nl.join((
    'let bpm=120,bpmAnchor=performance.now(),tapTimes=new Array(),bpmFxSync=false,lastVisualBeat=-1;',
    'function tapBpm(){const now=performance.now();if(tapTimes.length&&now-tapTimes.at(-1)>2000)tapTimes=new Array();tapTimes.push(now);if(tapTimes.length>6)tapTimes.shift();if(tapTimes.length>=2){const span=tapTimes.at(-1)-tapTimes.at(0),avg=span/(tapTimes.length-1);bpm=Math.max(40,Math.min(240,Math.round(60000/avg)));}bpmAnchor=now;lastVisualBeat=-1;updateBpmUi();}',
    'function adjBpm(d,m){bpm=Math.max(40,Math.min(240,Math.round(bpm*m+d)));updateBpmUi();}',
    'function toggleBpmFx(){bpmFxSync=!bpmFxSync;updateBpmUi();}',
    'function updateBpmUi(){document.querySelectorAll(".bpm-val").forEach(el=>el.textContent=bpm+" BPM");document.querySelectorAll(".bpm-sync-btn").forEach(b=>{b.textContent="'+drum+' Sync FX op BPM: "+(bpmFxSync?"ON":"OFF");b.classList.toggle("active",bpmFxSync);});}',
    'document.addEventListener("keydown",e=>{if(e.code==="KeyB"&&!e.repeat&&document.activeElement.tagName!=="INPUT"){tapBpm();}});',
    'setInterval(()=>{const beatMs=60000/bpm,pos=(performance.now()-bpmAnchor)/beatMs,bIdx=Math.floor(pos),frac=pos-bIdx;if(bIdx!==lastVisualBeat){lastVisualBeat=bIdx;document.querySelectorAll(".bpm-dot").forEach(d=>{d.style.background="#38bdf8";d.style.transform="scale(1.35)";});}else if(frac>0.25){document.querySelectorAll(".bpm-dot").forEach(d=>{d.style.background="#1e293b";d.style.transform="scale(1)";});}},25);'
))

if "function tapBpm()" not in u:
    u = u.replace("let fxState=", bpm_js + nl + "let fxState=", 1)

if "bpmFxSync" not in u:
    u = u.replace(
        "fxState.t+=0.05;",
        "if(bpmFxSync){fxState.t=((performance.now()-bpmAnchor)/(60000/bpm))*Math.PI;}else{fxState.t+=0.05;}",
        1
    )

open("ui.html", "w", encoding="utf-8").write(u)
print("BPM_BAR_OK_COUNT:", u.count("tapBpm()"))
