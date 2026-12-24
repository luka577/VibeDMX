lt, gt, sl, nl = chr(60), chr(62), chr(47), chr(10)
u = open("ui.html", encoding="utf-8").read()

backup_bar = "".join((
    f'{lt}div class="card row" style="margin-top:0;border-color:#16a34a66"{gt}',
    f'{lt}strong style="color:#4ade80;margin-right:auto"{gt}Show Backup (Lampen, Groepen & Scenes){lt}{sl}strong{gt}',
    f'{lt}button type="button" class="green" onclick="exportBackup()"{gt}Export Backup (.json){lt}{sl}button{gt}',
    f'{lt}button type="button" class="blue" onclick="document.getElementById(\'impFile\').click()"{gt}Import Backup{lt}{sl}button{gt}',
    f'{lt}input type="file" id="impFile" accept=".json" style="display:none" onchange="importBackup(this)"{gt}',
    f'{lt}{sl}div{gt}',
    f'{lt}div id="overlapWarn" class="card" style="display:none;border-color:#ef4444;background:#450a0a;color:#fca5a5;font-weight:600"{gt}{lt}{sl}div{gt}'
))
safety_js = nl.join((
    'function checkOverlaps(){var wb=document.getElementById("overlapWarn");if(!wb)return;var lib=getLib(),used={},warns=[];for(var i=0;i<data.fixtures.length;i++){var f=data.fixtures[i],chs=lib[f.type]||["Dimmer"];for(var c=0;c<chs.length;c++){var ch=f.start+c;if(used[ch])warns.push("CH "+ch+": "+used[ch]+" overlapt met "+f.name);else used[ch]=f.name;}}if(warns.length){wb.style.display="block";wb.textContent="LET OP - Kanaal-overlap: "+warns.slice(0,3).join(" | ");}else{wb.style.display="none";}}',
    'function exportBackup(){var blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"}),a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="VibeDMX_Backup_"+new Date().toISOString().slice(0,10)+".json";a.click();var st=document.getElementById("stat");if(st)st.textContent="Backup gedownload!";}',
    'function importBackup(inp){if(!inp.files||!inp.files[0])return;var r=new FileReader();r.onload=function(e){try{var d=JSON.parse(e.target.result);if(d&&Array.isArray(d.fixtures)){data=d;if(!data.scenes)data.scenes={};if(!data.custom_lib)data.custom_lib={};if(!Array.isArray(data.groups))data.groups=[];save();render();var st=document.getElementById("stat");if(st)st.textContent="Backup hersteld ("+data.fixtures.length+" lampen)";}}catch(err){var st=document.getElementById("stat");if(st)st.textContent="Ongeldig backupbestand";}};r.readAsText(inp.files[0]);inp.value="";}'
))

patch_div = f'{lt}div id="patch" class="panel"{gt}'
if 'id="overlapWarn"' not in u and patch_div in u:
    u = u.replace(patch_div, patch_div + nl + backup_bar, 1)
    u = u.replace('renderCatalog];', 'renderCatalog,checkOverlaps];', 1)
    u = u.replace(f'{lt}{sl}script{gt}', safety_js + nl + f'{lt}{sl}script{gt}', 1)
    open("ui.html", "w", encoding="utf-8").write(u)
print("STEP4_SAFETY_BACKUP_OK")
