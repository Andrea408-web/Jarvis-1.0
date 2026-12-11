/* One tool library; move existing buttons so their real handlers stay intact. */
(() => {
 const device=document.body.hasAttribute('data-device-app');if(!device&&!document.body.classList.contains('mac-console'))return;
 document.body.classList.add('jarvis-workspace');
 const header=document.querySelector(device?'body>header':'.topbar');if(!header)return;
 const drawer=document.createElement('dialog');drawer.id='workspace-tools';drawer.className='workspace-tools';drawer.innerHTML='<header><div><small>JARVIS / WERKZEUGE</small><h2>Was möchtest du erledigen?</h2></div><button type="button" data-close>Schließen</button></header><label>Werkzeug finden<input type="search" placeholder="Mail, Musik, Mac, Website …" aria-label="Werkzeuge durchsuchen"></label><section data-tool-group="Alltag"><h3>Alltag & Verbindungen</h3></section><section data-tool-group="Arbeiten"><h3>Erstellen & Arbeiten</h3></section><section data-tool-group="System"><h3>Geräte & System</h3></section><section data-tool-group="Mehr"><h3>Weitere Werkzeuge</h3></section><p data-empty hidden>Kein passendes Werkzeug. Du kannst Jarvis auch direkt fragen.</p>';
 document.body.append(drawer);drawer.querySelector('[data-close]').onclick=()=>drawer.close();
 const launch=document.createElement('button');launch.type='button';launch.id='workspace-tools-open';launch.className='secondary-button';launch.textContent='Werkzeuge';launch.onclick=()=>{arrange();drawer.showModal();drawer.querySelector('input').focus();};header.append(launch);
 const groups=Object.fromEntries([...drawer.querySelectorAll('[data-tool-group]')].map(e=>[e.dataset.toolGroup,e]));
 function group(node){const text=(node.textContent+' '+node.id).toLowerCase();return /hinweis|proaktiv|verbind|mail|kontakt|musik|player|radio|nachricht|welt|planer|erinner|spotify/.test(text)?'Alltag':/mac|gerät|handy|app installieren|zugriff|stimm|einricht|offline|vr|quest|fernseher|wake/.test(text)?'System':/code|website|studio|bauen|erfind|3d|agentur|agent|werkstatt|projekt|marke|video/.test(text)?'Arbeiten':'Mehr';}
 function arrange(){
  const selectors=device?'#quick-bar button,#quick-bar a,#view-setup>#connections-open':'.jarvis-area-shortcuts>button,.jarvis-area-shortcuts>a,#desktop-tools-host .extras-nav>button,#desktop-tools-host .extras-nav>a,#quick-bar button,#quick-bar a';
  for(const node of document.querySelectorAll(selectors)){if(drawer.contains(node)||node.id==='workspace-tools-open')continue;node.dataset.workspaceTool='true';groups[group(node)].append(node);}
  for(const section of Object.values(groups))section.hidden=!section.querySelector('[data-workspace-tool]');
  for(const id of ['jarvis-app-open','settings-top']){const node=document.getElementById(id);if(node&&!drawer.contains(node)){node.dataset.workspaceTool='true';if(id==='settings-top'){node.textContent='KI & Stimme';node.setAttribute('aria-label','KI und Stimme einstellen');}groups[id==='settings-top'?'System':'Mehr'].append(node);}}
  const voice=document.getElementById('wake-words'),settings=document.getElementById('hud-settings-content');if(voice&&settings&&voice.parentElement!==settings)settings.append(voice);
  const old=document.getElementById('desktop-tools-menu');if(old)old.hidden=true;
  if(!device){const title=document.querySelector('.page-heading h1');if(title)title.textContent='Bereit, Sir.';const subtitle=document.querySelector('.page-heading .eyebrow');if(subtitle)subtitle.textContent='DEIN PERSÖNLICHER ARBEITSRAUM';}
 }
 drawer.addEventListener('click',e=>{if(e.target.closest('[data-workspace-tool]'))drawer.close();});
 drawer.querySelector('input').oninput=e=>{const query=e.target.value.trim().toLocaleLowerCase('de');let count=0;for(const node of drawer.querySelectorAll('[data-workspace-tool]')){const show=node.textContent.toLocaleLowerCase('de').includes(query);node.hidden=!show;if(show)count++;}for(const section of Object.values(groups))section.hidden=![...section.querySelectorAll('[data-workspace-tool]')].some(n=>!n.hidden);drawer.querySelector('[data-empty]').hidden=count>0;};
 arrange();addEventListener('jarvis:apps-ready',arrange);addEventListener('jarvis:shell-ready',arrange);addEventListener('jarvis:ready',arrange);for(const delay of [200,900,2500])setTimeout(arrange,delay);
 window.JarvisWorkspace={open:()=>launch.click(),arrange};
})();
