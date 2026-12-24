lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)
u = open("ui.html", encoding="utf-8").read()

sc_controls = "".join((
    f'{lt}div class="card row" style="margin-top:0;border-color:#38bdf855"{gt}',
    f'{lt}span{gt}Fade-tijd:{lt}{sl}span{gt}',
    f'{lt}input type="range" class="rng" id="fadeTime" min="0" max="5" step="0.5" value="1.5" style="max-width:160px" oninput="document.getElementById(\'fadeVal\').textContent=this.value+\'s\'"{gt}',
    f'{lt}strong id="fadeVal" style="color:#38bdf8;min-width:36px"{gt}1.5s{lt}{sl}strong{gt}',
    f'{lt}button type="button" id="chaseBtn" class="blue" onclick="toggleSceneChase()"{gt}Auto-Chase op BPM: OFF{lt}{sl}button{gt}',
    f'{lt}select id="chaseBeats" onchange="chaseStepBeats=+this.value"{gt}',
    f'{lt}option value="1"{gt}Elke 1 Beat{lt}{sl}option{gt}',
    f'{lt}option value="2"{gt}Elke 2 Beats{lt}{sl}option{gt}',
    f'{lt}option value="4" selected{gt}Elke 4 Beats (1 maat){lt}{sl}option{gt}',
    f'{lt}option value="8"{gt}Elke 8 Beats{lt}{sl}option{gt}',
    f'{lt}{sl}select{gt}',
    f'{lt}{sl}div{gt}'
))
sc_js = nl.join((
    'var fadeTmr=null,sceneChaseOn=false,chaseStepBeats=4,chaseIdx=0,lastChaseStep=-1;',
    'function loadSc(n){var target=data.scenes[n];if(!target)return;if(fadeTmr)clearInterval(fadeTmr);var ftEl=document.getElementById("fadeTime"),sec=ftEl?parseFloat(ftEl.value):0;if(!sec||sec<=0){for(var i=0;i<512;i++){dmx[i]=target[i]||0;sync(i);}updateSwatches();push();return;}var startDmx=dmx.slice(),steps=Math.max(1,Math.round(sec*25)),step=0;fadeTmr=setInterval(function(){step++;var p=Math.min(1,step/steps);for(var i=0;i<512;i++){var a=startDmx[i]||0,b=target[i]||0,v=Math.round(a+(b-a)*p);if(dmx[i]!==v){dmx[i]=v;sync(i);}}updateSwatches();push();if(p>=1){clearInterval(fadeTmr);fadeTmr=null;}},40);}',
    'function toggleSceneChase(){sceneChaseOn=!sceneChaseOn;lastChaseStep=-1;var b=document.getElementById("chaseBtn");if(b){b.textContent="Auto-Chase op BPM: "+(sceneChaseOn?"ON":"OFF");b.className=sceneChaseOn?"green":"blue";}}',
    'setInterval(function(){if(!sceneChaseOn)return;var ks=Object.keys(data.scenes||{});if(ks.length<2)return;var beatMs=60000/bpm,stepIdx=Math.floor((Date.now()-bpmAnchor)/(beatMs*chaseStepBeats));if(stepIdx!==lastChaseStep){lastChaseStep=stepIdx;var nm=ks[chaseIdx%ks.length];chaseIdx++;loadSc(nm);var st=document.getElementById("stat");if(st)st.textContent="Auto-Chase: "+nm;}},40);'
))

target_div = f'{lt}div id="scenes" class="panel"{gt}'
if 'id="fadeTime"' not in u and target_div in u:
    u = u.replace(target_div, target_div + nl + sc_controls, 1)
    u = u.replace(f'{lt}{sl}script{gt}', sc_js + nl + f'{lt}{sl}script{gt}', 1)
    open("ui.html", "w", encoding="utf-8").write(u)
print("STEP2_SCENES_CROSSFADE_OK")
