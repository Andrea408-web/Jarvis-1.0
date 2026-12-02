import '/dual-assistants.js';
import '/local-tools.js';
import '/assistant-setup.js';
import '/web-routines.js';
import '/qwen-mode.js';
import '/mac-desktop.js';
import '/capabilities.js';
/* Shared original symbols and source links. The former phone-shaped app launcher is retired. */
const paths={discord:'M3 5h18v12H9l-6 4V5Zm5 6h1m3 0h1m3 0h1',media:'M4 4h16v16H4V4Zm6 4 6 4-6 4V8Z',home:'M4 7h6v6H4zM14 7h6v6h-6zM4 17h6v4H4zM14 17h6v4h-6z',phone:'M6 3h4l1 5-3 2a14 14 0 0 0 6 6l2-3 5 1v4c0 2-2 3-4 2C9 18 5 14 3 7c-1-2 1-4 3-4Z',lab:'M9 3h6M10 3v6L4 19c-.5 1 .2 2 1.5 2h13c1.3 0 2-1 1.5-2L14 9V3M8 14h8M10 17h1M14 18h1',aeris:'M12 2 3 18h18L12 2Zm0 6-4 8h8l-4-8ZM6 21h12',jarvis:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-4 0a5 5 0 1 1-10 0 5 5 0 0 1 10 0ZM12 1v4M12 19v4M1 12h4M19 12h4',astra:'M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M5 19l3-3M16 8l3-3M12 7l5 5-5 5-5-5 5-5Z',notes:'M6 3h9l4 4v14H6V3Zm9 0v5h4M9 12h7M9 16h5',plan:'M5 5h14v16H5V5ZM8 2v6M16 2v6M5 10h14M9 14h2M14 14h2M9 18h2',brand:'m3 12 9-9h8v8l-9 10-8-9Zm13-5h1M7 12l5 5',tools:'m15 3-3 5 4 4 5-3a7 7 0 0 1-8 7l-6 6-4-4 6-6a7 7 0 0 1 6-9Z',close:'m6 6 12 12M6 18 18 6',arrow:'M4 12h16M14 6l6 6-6 6'};
export function icon(name){return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(paths[name]||paths.jarvis)+'"/></svg>';}
const css=document.createElement('link');css.rel='stylesheet';css.href='/app-menu.css';document.head.append(css);
for(const button of document.querySelectorAll('[data-voice-message-open]'))button.addEventListener('click',async()=>{
 if(window.JarvisBridge?.sendMessage){await window.JarvisBridge.sendMessage('Öffne Sprachnachrichten');return;}
 // The standalone panel is the same existing voice-message flow, not a new app.
 location.assign('/contacts-panel#'+encodeURIComponent(JSON.stringify({kind:'mail',voice:true,voicePreset:'own',heard:'Öffne Sprachnachrichten',recipient:'',text:''})));
});
// Keep the user's existing saved workshop accessible without the retired app grid.
const archiveHost=document.querySelector('.jarvis-area-shortcuts');
if(archiveHost){
 const archive=document.createElement('button');archive.type='button';archive.className='jarvis-saved-projects';archive.textContent='Gespeicherte Bauprojekte';
 archive.onclick=async()=>{try{const workshop=await import('/workshop.js');await workshop.open('',{draftOnly:true});const load=document.getElementById('build-load');if(load&&!load.disabled)load.click();}catch(error){window.JarvisBridge?.message('error','Gespeicherter Bauentwurf konnte nicht geöffnet werden: '+error.message);}};
 archiveHost.append(archive);
}
function sourceLinks(host,sources){for(const source of (Array.isArray(sources)?sources:[]).slice(0,3)){try{const url=new URL(source.url);if(url.protocol!=='https:'||url.username||url.password||url.href.length>2200)continue;const a=document.createElement('a');a.href=url.href;a.target='_blank';a.rel='noopener noreferrer';a.className='jarvis-source-link';a.textContent='Quelle: '+String(source.title||url.hostname).slice(0,180);host.append(a);}catch(_){}}}
window.JarvisApps={open:()=>document.getElementById('focus-window-launch')?.click(),sources:sourceLinks};window.dispatchEvent(new Event('jarvis:apps-ready'));
