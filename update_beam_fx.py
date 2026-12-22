import os

lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)

# 1. Verhoog versie naar v3.1.1 in app.py en build.py voor de auto-updater
a = open("app.py", encoding="utf-8").read()
a = a.replace('APP_VERSION = "v3.1.0"', 'APP_VERSION = "v3.1.1"')
open("app.py", "w", encoding="utf-8").write(a)

if os.path.exists("build.py"):
    b = open("build.py", encoding="utf-8").read()
    b = b.replace("3, 1, 0, 0", "3, 1, 1, 0").replace("3.1.0", "3.1.1")
    open("build.py", "w", encoding="utf-8").write(b)

u = open("ui.html", encoding="utf-8").read()

beam_css = ".bfx-btn.active{background:#16a34a;border-color:#4ade80;color:#fff;box-shadow:0 0 12px #16a34a88}"

beam_card = nl.join((
    f'{lt}div class="card" style="border-color:#16a34a88"{gt}',
    f'{lt}strong style="color:#4ade80"{gt}🔦 BEAM FX ENGINE (Groep Dimmer &amp; Shutter){lt}{sl}strong{gt}',
    f'{lt}div id="bfxBtns" class="row"{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Speed{lt}{sl}span{gt}{lt}input type="range" class="rng" id="bfxSpd" min="1" max="100" value="45" oninput="fxState.bSpeed=+this.value"{gt}{lt}span id="bfxSpdV" style="width:32px"{gt}45{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}div class="row"{gt}{lt}span style="width:85px"{gt}Spread{lt}{sl}span{gt}{lt}input type="range" class="rng" id="bfxSpr" min="0" max="100" value="60" oninput="fxState.bSpread=+this.value"{gt}{lt}span id="bfxSprV" style="width:32px"{gt}60{lt}{sl}span{gt}{lt}{sl}div{gt}',
    f'{lt}{sl}div{gt}'
))
beam_js_init = nl.join((
    'fxState.bType="off";fxState.bSpeed=45;fxState.bSpread=60;',
    'const BFX_TYPES=new Array(new Array("off","Off"),new Array("pulse","🌊 Wave Pulse"),new Array("chase","⚡ Step Chase"),new Array("center","💥 Center-Out"),new Array("alt","🔀 Odd / Even"),new Array("twinkle","✨ Twinkle"),new Array("strobe","🌩️ Strobe Burst"));'
))

beam_tick = nl.join((
    '    if(fxState.bType!=="off"){',
    '      const bph=fxState.t*(fxState.bSpeed*0.11)-(fx*(fxState.bSpread*0.08));',
    '      let lvl=255;',
    '      if(fxState.bType==="pulse"){lvl=Math.round((0.5+0.5*Math.sin(bph*2.0))*255);}',
    '      else if(fxState.bType==="chase"){lvl=Math.sin(bph*2.2)>0.45?255:0;}',
    '      else if(fxState.bType==="center"){const d=Math.hypot(fx-0.5,fy-0.5)*2;lvl=Math.round((0.5+0.5*Math.sin(fxState.t*(fxState.bSpeed*0.12)-d*(fxState.bSpread*0.1)))*255);}',
    '      else if(fxState.bType==="alt"){const flip=Math.sin(fxState.t*(fxState.bSpeed*0.14))>=0;lvl=((idx%2===0)===flip)?255:0;}',
    '      else if(fxState.bType==="twinkle"){lvl=Math.random()<(fxState.bSpeed/150)?255:35;}',
    '      else if(fxState.bType==="strobe"){lvl=Math.sin(fxState.t*(18+fxState.bSpeed*0.6))>=0?255:0;}',
    '      if(chs.includes("Dimmer")){const di=s+chs.indexOf("Dimmer");dmx.splice(di,1,lvl);sync(di);}',
    '      else{const scale=lvl/255;new Array("Red","Green","Blue","White").forEach(col=>{const ci=chs.indexOf(col);if(ci>=0){dmx.splice(s+ci,1,Math.round(dmx.at(s+ci)*scale));sync(s+ci);}});}',
    '    }'
))

end_style = f"{lt}{sl}style{gt}"
mfx_marker = f'{lt}span id="mfxFanV" style="width:32px"{gt}50{lt}{sl}span{gt}{lt}{sl}div{gt}{lt}{sl}div{gt}'

if end_style in u and ".bfx-btn" not in u:
    u = u.replace(end_style, beam_css + nl + end_style, 1)
if mfx_marker in u and 'id="bfxBtns"' not in u:
    u = u.replace(mfx_marker, mfx_marker + nl + beam_card, 1)
if "const CFX_TYPES=" in u and "BFX_TYPES" not in u:
    u = u.replace("const CFX_TYPES=", beam_js_init + nl + "const CFX_TYPES=", 1)
if "mfxBtns.replaceChildren" in u and "bfxBtns.replaceChildren" not in u:
    u = u.replace(
        "function stopAllFx(){",
        'bfxBtns.replaceChildren(...BFX_TYPES.map(pair=>{const b=mk("button","fx-btn bfx-btn"+(fxState.bType===pair.at(0)?" active":""),pair.at(1));b.onclick=()=>{fxState.bType=pair.at(0);renderFxTargets();};return b;}));}' + nl + 'function stopAllFx(){fxState.bType="off";',
        1
    )
    u = u.replace('return b;}));}', 'return b;}));', 1)
if 'if(fxState.cType==="off"&&fxState.mType==="off")return;' in u:
    u = u.replace('if(fxState.cType==="off"&&fxState.mType==="off")return;', 'bfxSpdV.textContent=fxState.bSpeed;bfxSprV.textContent=fxState.bSpread;if(fxState.cType==="off"&&fxState.mType==="off"&&fxState.bType==="off")return;', 1)
if 'if(chs.includes("Motor")){const mi=s+chs.indexOf("Motor");dmx.splice(mi,1,Math.min(255,Math.round(40+fxState.mSpeed*2.1)));sync(mi);}}' in u and 'fxState.bType!=="off"' not in u:
    u = u.replace(
        'if(chs.includes("Motor")){const mi=s+chs.indexOf("Motor");dmx.splice(mi,1,Math.min(255,Math.round(40+fxState.mSpeed*2.1)));sync(mi);}}',
        'if(chs.includes("Motor")){const mi=s+chs.indexOf("Motor");dmx.splice(mi,1,Math.min(255,Math.round(40+fxState.mSpeed*2.1)));sync(mi);}}' + nl + beam_tick,
        1
    )

open("ui.html", "w", encoding="utf-8").write(u)
print("BEAM_FX_ENGINE_OK")
