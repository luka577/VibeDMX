lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)
u = open("ui.html", encoding="utf-8").read()

prop_css = nl.join((
    ".sprop{position:absolute;transform:translate(-50%,-50%);cursor:move;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:11px;border-radius:8px;z-index:1}",
    ".prop-truss{width:76%;height:18px;background:repeating-linear-gradient(45deg,#334155,#334155 6px,#1e293b 6px,#1e293b 12px);border:2px solid #94a3b8;color:#e2e8f0}",
    ".prop-booth{width:150px;height:52px;background:linear-gradient(180deg,#1e293b,#0f172a);border:2px solid #38bdf8;color:#38bdf8;box-shadow:0 0 15px #0284c755}",
    ".prop-sub{width:46px;height:58px;background:#090d16;border:2px solid #a855f7;color:#d8b4fe}",
    ".prop-floor{width:220px;height:120px;background:radial-gradient(circle,#9333ea22,#0284c711);border:2px dashed #475569;color:#94a3b8;z-index:0}"
))

prop_bar = "".join((
    f'{lt}div class="row" style="margin-top:8px"{gt}',
    f'{lt}small style="color:#94a3b8"{gt}Podium opbouw:{lt}{sl}small{gt}',
    f'{lt}button type="button" onclick="addProp(\'truss\')"{gt}+ Truss Balk{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="addProp(\'booth\')"{gt}+ DJ Booth{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="addProp(\'sub\')"{gt}+ Subwoofer{lt}{sl}button{gt}',
    f'{lt}button type="button" onclick="addProp(\'floor\')"{gt}+ Dansvloer{lt}{sl}button{gt}',
    f'{lt}button type="button" class="bo" onclick="clearProps()"{gt}Wis Objecten{lt}{sl}button{gt}',
    f'{lt}small style="color:#64748b;margin-left:auto"{gt}(Sleep alles • Dubbelklik object = weg){lt}{sl}small{gt}',
    f'{lt}{sl}div{gt}'
))

smoke_btns = "".join((
    f'{lt}button type="button" id="smokeHold" class="fx-btn" style="display:none;border-color:#94a3b8" onmousedown="fireSmoke(255)" onmouseup="fireSmoke(0)" onmouseleave="fireSmoke(0)"{gt}Smoke (Vasthouden){lt}{sl}button{gt}',
    f'{lt}button type="button" id="smokeBurst" class="fx-btn" style="display:none;border-color:#38bdf8" onclick="burstSmoke()"{gt}Smoke 3s Burst{lt}{sl}button{gt}'
))
stage_js = nl.join((
    'function makeDrag(el,obj){el.style.zIndex=obj.type==="floor"?"0":"3";el.onmousedown=function(ev){ev.preventDefault();var ar=document.getElementById("stageArena");if(!ar)return;var rect=ar.getBoundingClientRect();document.onmousemove=function(mv){obj.x=Math.max(0.05,Math.min(0.95,(mv.clientX-rect.left)/rect.width));obj.y=Math.max(0.08,Math.min(0.92,(mv.clientY-rect.top)/rect.height));el.style.left=(obj.x*100)+"%";el.style.top=(obj.y*100)+"%";};document.onmouseup=function(){document.onmousemove=null;document.onmouseup=null;save();};};}',
    'function addProp(t){if(!Array.isArray(data.stage_items))data.stage_items=[];var names={truss:"TRUSS",booth:"DJ BOOTH",sub:"SUB",floor:"DANSVLOER"};var ys={truss:0.20,booth:0.35,sub:0.42,floor:0.72};data.stage_items.push({type:t,label:names[t]||t,x:0.50,y:ys[t]||0.50});save();renderStage();}',
    'function clearProps(){data.stage_items=[];save();renderStage();}',
    'function renderStage(){var ar=document.getElementById("stageArena");if(!ar)return;if(!Array.isArray(data.stage_items))data.stage_items=[];var arr=[mk("span","arena-lbl","VOORKANT PODIUM / PUBLIEK")];for(var p=0;p<data.stage_items.length;p++){(function(idx){var it=data.stage_items[idx],el=mk("div","sprop prop-"+it.type,it.label);el.style.left=(it.x*100)+"%";el.style.top=(it.y*100)+"%";el.ondblclick=function(){data.stage_items.splice(idx,1);save();renderStage();};makeDrag(el,it);arr.push(el);})(p);}for(var i=0;i<data.fixtures.length;i++){var f=data.fixtures[i];if(typeof f.x!=="number")f.x=(i+1)/(data.fixtures.length+1);if(typeof f.y!=="number")f.y=0.45;var nd=mk("div","fnode",f.name);nd.id="stnode-"+i;nd.style.left=(f.x*100)+"%";nd.style.top=(f.y*100)+"%";makeDrag(nd,f);arr.push(nd);}setEl(ar,arr);updateSwatches();}',
    'function hasSmokeFix(){var lib=getLib();for(var i=0;i<data.fixtures.length;i++){var chs=lib[data.fixtures[i].type]||[];for(var c=0;c<chs.length;c++){var r=chs[c].toLowerCase();if(r.indexOf("fog")>=0||r.indexOf("smoke")>=0)return true;}}return false;}',
    'function updateSmokeBtn(){var show=hasSmokeFix()?"inline-block":"none";var b1=document.getElementById("smokeHold"),b2=document.getElementById("smokeBurst");if(b1)b1.style.display=show;if(b2)b2.style.display=show;}',
    'function fireSmoke(val){var lib=getLib(),b1=document.getElementById("smokeHold");if(b1)b1.classList.toggle("active",val>0);for(var i=0;i<data.fixtures.length;i++){var f=data.fixtures[i],chs=lib[f.type]||[],s=f.start-1;for(var c=0;c<chs.length;c++){var r=chs[c].toLowerCase();if(r.indexOf("fog")>=0||r.indexOf("smoke")>=0){dmx[s+c]=val;sync(s+c);}}}push();}',
    'var smokeTmr=null;function burstSmoke(){if(smokeTmr)clearTimeout(smokeTmr);var b2=document.getElementById("smokeBurst");if(b2)b2.classList.add("active");fireSmoke(255);smokeTmr=setTimeout(function(){fireSmoke(0);if(b2)b2.classList.remove("active");smokeTmr=null;},3000);}'
))

if ".prop-truss" not in u:
    u = u.replace(f'{lt}{sl}style{gt}', prop_css + nl + f'{lt}{sl}style{gt}', 1)
if 'addProp(' not in u and "autoLayout('corners')" in u:
    pos = u.find(f'{lt}{sl}div{gt}', u.find("autoLayout('corners')")) + 6
    u = u[:pos] + nl + prop_bar + u[pos:]
if 'id="smokeHold"' not in u and 'id="fp-4"' in u:
    pos2 = u.find(f'{lt}{sl}div{gt}', u.find('id="fp-4"'))
    u = u[:pos2] + smoke_btns + u[pos2:]
if 'updateSmokeBtn' not in u:
    u = u.replace('renderCatalog,checkOverlaps];', 'renderCatalog,checkOverlaps,updateSmokeBtn];', 1)
    u = u.replace(f'{lt}{sl}script{gt}', stage_js + nl + f'{lt}{sl}script{gt}', 1)

open("ui.html", "w", encoding="utf-8").write(u)
print("STEP5_STAGE_SMOKE_OK")
