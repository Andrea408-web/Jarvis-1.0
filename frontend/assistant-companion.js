/* Role-specific companion; failed native windows never count as opened. */
(() => {

 const role=()=>window.JarvisDual?.activeMode()==='dual'?'dual':'qwen';
 function offer(card,text){for(const [actor,label]of [['qwen','Mit Qwen ausführen'],['dual','Mit beiden ausführen']]){const button=document.createElement('button');button.type='button';button.className='message-action';button.textContent=label;button.onclick=async()=>{try{if(actor==='dual')await JarvisDual.open('dual');else if(!await JarvisQwen.select('qwen'))return;await JarvisBridge.sendMessage(text);}catch(e){JarvisBridge.message('error',e.message);}};card.append(button);}}
 function browser(actor=role()){const win=window.open('/assistant-companion?actor='+actor,'JarvisCompanion-'+actor,'popup=yes,width=330,height=430');if(!win)throw Error('Das kleine Fenster wurde blockiert. Erlaube Pop-ups für Jarvis und tippe erneut auf Begleiter.');return win;}
 async function ensure(actor=role()){if(!['qwen','dual'].includes(actor))return false;try{const result=await JarvisBridge.api('/api/assistant-companion/open',{method:'POST',body:JSON.stringify({actor})});if(!result.visible)throw Error('Das Mac-Fenster hat sich noch nicht sichtbar gemeldet.');return true;}catch(error){const card=JarvisBridge.message('notice',error.message+' Du kannst den Browser-Begleiter öffnen.');const button=document.createElement('button');button.type='button';button.textContent='Kleinen Browser-Begleiter öffnen';button.onclick=()=>{try{browser(actor);}catch(e){JarvisBridge.message('error',e.message);}};card.append(button);return false;}}
 window.JarvisAssistantCompanion={ensure,browser,offer};
 const host=document.querySelector('.jarvis-area-shortcuts');if(host){const button=document.createElement('button');button.type='button';button.id='assistant-companion-open';button.textContent='Qwen / Dual · Begleiter';button.onclick=()=>ensure(role());host.append(button);}
})();
