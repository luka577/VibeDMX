lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)
u = open("ui.html", encoding="utf-8").read()

flash_bar = "".join((
    f'{lt}div id="flashBar" style="background:#111622;padding:6px 16px;display:flex;align-items:center;gap:8px;border-bottom:1px solid #262f40;flex-wrap:wrap"{gt}',
    f'{lt}small style="color:#94a3b8;font-weight:700"{gt}FLASH PADS:{lt}{sl}small{gt}',
    f'{lt}button type="button" id="fp-1" class="fx-btn" onpointerdown="startFlash(1)" onpointerup="stopFlash()" onpointerleave="stopFlash()"{gt}[1] White Blinder{lt}{sl}button{gt}',
    f'{lt}button type="button" id="fp-2" class="fx-btn" onpointerdown="startFlash(2)" onpointerup="stopFlash()" onpointerleave="stopFlash()"{gt}[2] Mega Strobe{lt}{sl}button{gt}',
    f'{lt}button type="button" id="fp-3" class="fx-btn" onpointerdown="startFlash(3)" onpointerup="stopFlash()" onpointerleave="stopFlash()"{gt}[3] UV / Blue Drop{lt}{sl}button{gt}',
    f'{lt}button type="button" id="fp-4" class="fx-btn" onpointerdown="startFlash(4)" onpointerup="stopFlash()" onpointerleave="stopFlash()"{gt}[4] Motor Burst{lt}{sl}button{gt}',
    f'{lt}{sl}div{gt}'
))
flash_js = nl.join((
    'var flashSnap=null,flashMode=0;',
    'function startFlash(m){if(flashMode===m)return;if(!flashSnap)flashSnap=dmx.slice();flashMode=m;var b=document.getElementById("fp-"+m);if(b)b.classList.add("active");var lib=getLib();for(var i=0;i<data.fixtures.length;i++){var f=data.fixtures[i],chs=lib[f.type]||[],s=f.start-1;for(var c=0;c<chs.length;c++){var r=chs[c],ch=s+c;if(m===1){if(["Dimmer","Red","Green","Blue","White","Red/Purple","Green/Blue","White/Orange"].indexOf(r)>=0)dmx[ch]=255;if(r==="Strobe"||r==="Program")dmx[ch]=0;}else if(m===2){if(["Dimmer","Strobe","Red","Green","Blue","White","Red/Purple","Green/Blue","White/Orange"].indexOf(r)>=0)dmx[ch]=255;if(r==="Program")dmx[ch]=0;}else if(m===3){if(["Dimmer","Blue","UV","Green/Blue"].indexOf(r)>=0)dmx[ch]=255;if(["Red","Green","White","Red/Purple","White/Orange","Strobe","Program"].indexOf(r)>=0)dmx[ch]=0;}else if(m===4){if(r==="Motor"||r==="Dimmer")dmx[ch]=255;if(r==="Program")dmx[ch]=0;}}}push();}',
    'function stopFlash(){if(!flashSnap)return;for(var p=1;p<=4;p++){var b=document.getElementById("fp-"+p);if(b)b.classList.remove("active");}dmx=flashSnap.slice();flashSnap=null;flashMode=0;for(var i=0;i<512;i++)sync(i);updateSwatches();push();}',
    'document.addEventListener("keydown",function(e){if(e.repeat||document.activeElement.tagName==="INPUT")return;if(e.key==="1")startFlash(1);else if(e.key==="2")startFlash(2);else if(e.key==="3")startFlash(3);else if(e.key==="4")startFlash(4);});',
    'document.addEventListener("keyup",function(e){if(e.key==="1"||e.key==="2"||e.key==="3"||e.key==="4")stopFlash();});'
))

if 'id="flashBar"' not in u:
    u = u.replace(f'{lt}div class="tabs"{gt}', flash_bar + nl + f'{lt}div class="tabs"{gt}', 1)
    u = u.replace(f'{lt}{sl}script{gt}', flash_js + nl + f'{lt}{sl}script{gt}', 1)
    open("ui.html", "w", encoding="utf-8").write(u)
print("STEP1_FLASH_PADS_OK")
