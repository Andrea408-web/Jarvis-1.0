/* Explicit Safari connection; no extension, cookies or password access. */
let dialog=null,tabChoices=[];
const css=document.createElement('link');css.rel='stylesheet';css.href='/browser-workspace.css';document.head.append(css);
const node=(tag,text,parent)=>{const e=document.createElement(tag);if(text)e.textContent=text;parent?.append(e);return e;};
const api=(path,body)=>window.JarvisBridge.api('/api/browser-workspace/'+path,body===undefined?{}:{method:'POST',body:JSON.stringify(body)});
function button(text,parent,fn){const b=node('button',text,parent);b.type='button';b.className='secondary-button';b.onclick=fn;return b;}
function shell(title){const d=node('dialog',null,document.body);d.className='browser-workspace-dialog extras-dialog';node('h2',title,d);d.addEventListener('close',()=>d.remove(),{once:true});return d;}
async function open(){
 if(dialog?.open)return;dialog=shell('Browser verbinden');
 node('p','Öffne die gewünschte HTTPS-Seite in Safari. Gib dann genau diesen Tab frei. Qwen kann Seitentext und Schaltflächen lesen; Klicks und Texteingaben brauchen jeweils deine Bestätigung. Cookies, Passwörter und vorhandene Feldwerte werden nicht ausgelesen.',dialog);
 const hint=node('p','Am Mac kann Safari die Freigabe „JavaScript von Apple Events erlauben“ und macOS die Automation-Freigabe verlangen. Dafür ist keine zusätzliche App nötig.',dialog);hint.className='browser-connection-hint';
 const status=node('p','Verbindung wird geprüft …',dialog);status.setAttribute('role','status');
 const selectLabel=node('label','Safari-Tab auswählen',dialog),select=node('select',null,selectLabel);select.id='browser-tab-select';node('option','Aktuell geöffneter Safari-Tab',select).value='';
 const consent=node('label',null,dialog),check=node('input',null,consent);check.type='checkbox';consent.append(document.createTextNode(' Den geöffneten Safari-Tab für meine lokale KI freigeben.'));
 const connect=button('Geöffneten Tab verbinden',dialog,async()=>{if(!check.checked){status.textContent='Bitte zuerst den Zugriff auf diesen Tab freigeben.';return;}connect.disabled=true;try{const data=await api('connect',{approved:true,...(select.value!==''?Object.fromEntries(['window_id','tab_index','url'].map(k=>[k,tabChoices[Number(select.value)][k]])):{})});status.textContent='Verbunden: '+data.page.title+' · '+data.page.url;disconnect.disabled=false;window.JarvisBridge.message('notice','Safari verbunden: '+data.page.title+'. Du kannst Qwen jetzt sagen, was du auf dieser Seite erledigen möchtest.');}catch(e){status.textContent=e.message;}finally{connect.disabled=false;}});
 const disconnect=button('Verbindung trennen',dialog,async()=>{try{await api('disconnect',{});status.textContent='Browserzugriff und offene Klickfreigaben sind aufgehoben.';disconnect.disabled=true;}catch(e){status.textContent=e.message;}});
 button('Schließen',dialog,()=>dialog.close());dialog.showModal();
 try{const listed=await api('tabs');tabChoices=listed.tabs||[];for(const [i,t]of tabChoices.entries())node('option',(t.title||t.url)+' · '+t.url,select).value=String(i);if(tabChoices.length)select.value='0';}catch(e){hint.textContent+=' '+e.message;}
 try{const state=await api('status');status.textContent=state.connected?'Verbunden: '+state.url:state.supported?'Noch kein Safari-Tab freigegeben.':'Für diese Verbindung muss Jarvis direkt auf deinem Mac laufen.';disconnect.disabled=!state.connected;}catch(e){status.textContent=e.message;}
}
function review(plan){
 const d=shell('Browseraktion prüfen');
 node('p',plan.url,d);node('p',(plan.action==='fill'?'Text eingeben in: ':'Klicken auf: ')+plan.target.label,d);
 if(plan.target.href)node('p','Linkziel: '+plan.target.href,d);if(plan.action==='fill')node('pre',plan.text,d);
 node('p','Diese Freigabe gilt einmalig und für höchstens zwei Minuten. Bei geänderter Seite oder anderem Ziel wird gestoppt. Eine Aktion kann Daten an die Website senden.',d);
 const label=node('label',null,d),check=node('input',null,label);check.type='checkbox';label.append(document.createTextNode(' Genau diese angezeigte Aktion ausführen.'));
 const status=node('p','Noch nichts ausgeführt.',d);status.setAttribute('role','status');
 const run=button('Bestätigen und ausführen',d,async()=>{if(!check.checked){status.textContent='Bitte die angezeigte Aktion bestätigen.';return;}run.disabled=true;try{const data=await api('execute',{id:plan.id,approved:true});status.textContent=data.message;window.JarvisBridge.message('notice',data.message+' Prüfe das Ergebnis in Safari. Bei einer neuen Seite den Tab erneut verbinden.');}catch(e){status.textContent=e.message;}});
 button('Schließen',d,()=>d.close());d.showModal();
}
window.JarvisBrowserWorkspace={open,review};
function install(){const host=document.querySelector('.jarvis-area-shortcuts');if(!host||document.getElementById('browser-connect-open'))return;button('Browser verbinden',host,open).id='browser-connect-open';button('Verlauf & Wissen',host,()=>window.JarvisDual.details()).id='assistant-history-open';}
if(window.JarvisBridge)JarvisBridge.ready.then(install);else addEventListener('jarvis:ready',install,{once:true});
