lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)
u = open("ui.html", encoding="utf-8").read()

pal_row = "".join((
    f'{lt}div class="row"{gt}',
    f'{lt}small style="color:#94a3b8"{gt}Palet:{lt}{sl}small{gt}',
    f'{lt}button type="button" onclick="setFxPal(\'#ff2a00\',\'#ffaa00\')"{gt}Fire{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="setFxPal(\'#00e5ff\',\'#1e40af\')"{gt}Ice{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="setFxPal(\'#ff007f\',\'#00f0ff\')"{gt}Cyberpunk{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="setFxPal(\'#00ff66\',\'#ffee00\')"{gt}Tropical{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="setFxPal(\'#ffffff\',\'#d97706\')"{gt}Club Gold{lt}{sl}button{gt}',
    f'{lt}{sl}div{gt}'
))

lim_row = "".join((
    f'{lt}div class="row"{gt}',
    f'{lt}span style="width:85px"{gt}Pan Limit{lt}{sl}span{gt}',
    f'{lt}input type="range" class="rng" id="mfxPanLim" min="10" max="100" value="100" oninput="fxState.mPanLim=+this.value;document.getElementById(\'mfxPanLimV\').textContent=this.value+\'%\'"{gt}',
    f'{lt}span id="mfxPanLimV" style="width:38px"{gt}100%{lt}{sl}span{gt}',
    f'{lt}span style="width:75px"{gt}Tilt Limit{lt}{sl}span{gt}',
    f'{lt}input type="range" class="rng" id="mfxTiltLim" min="10" max="100" value="100" oninput="fxState.mTiltLim=+this.value;document.getElementById(\'mfxTiltLimV\').textContent=this.value+\'%\'"{gt}',
    f'{lt}span id="mfxTiltLimV" style="width:38px"{gt}100%{lt}{sl}span{gt}',
    f'{lt}{sl}div{gt}'
))
fx_js = nl.join((
    'fxState.mPanLim=100;fxState.mTiltLim=100;',
    'function setFxPal(c1,c2){fxState.c1=c1;fxState.c2=c2;var e1=document.getElementById("cfxCol1"),e2=document.getElementById("cfxCol2");if(e1)e1.value=c1;if(e2)e2.value=c2;var st=document.getElementById("stat");if(st)st.textContent="FX Palet: "+c1+" / "+c2;}'
))

col_anchor = f'{lt}input type="color" class="clr" id="cfxCol2"'
if 'setFxPal(' not in u and col_anchor in u:
    end_c = u.find(f'{lt}{sl}div{gt}', u.find(col_anchor)) + 6
    u = u[:end_c] + nl + pal_row + u[end_c:]

fan_anchor = 'id="mfxFanV"'
if 'id="mfxPanLim"' not in u and fan_anchor in u:
    end_m = u.find(f'{lt}{sl}div{gt}', u.find(fan_anchor)) + 6
    u = u[:end_m] + nl + lim_row + u[end_m:]

u = u.replace('pan=128+Math.cos(mph)*amp,tilt=128+Math.sin(mph)*amp;', 'pan=128+Math.cos(mph)*amp*((fxState.mPanLim||100)/100),tilt=128+Math.sin(mph)*amp*((fxState.mTiltLim||100)/100);')
u = u.replace(f'{lt}{sl}script{gt}', fx_js + nl + f'{lt}{sl}script{gt}', 1)
open("ui.html", "w", encoding="utf-8").write(u)
print("STEP3_FX_PALETTES_LIMITS_OK")
