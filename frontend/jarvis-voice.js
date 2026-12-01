/* Thorsten by default; optional provider voice is an explicit choice, never a fallback. */
'use strict';
(()=>{
 const requests=new Set();
 window.JarvisVoice={
  render(text,preset='jarvis',options={}){
   const request={controller:new AbortController(),background:options.background===true,id:crypto.randomUUID()};requests.add(request);
   const settings=window.JarvisBridge.getSettings(),cloud=settings.voice_engine==='elevenlabs';if(cloud&&!settings.elevenlabs_enabled){requests.delete(request);return Promise.reject(Error('ElevenLabs ist ausgewählt, aber nicht freigegeben. Wähle Thorsten oder aktiviere die optionale Stimme ausdrücklich.'));}request.cloud=cloud;
   return window.JarvisBridge.api(cloud?'/api/voice':'/api/natural-voice/speak',{method:'POST',body:JSON.stringify(cloud?{text:text.slice(0,1800)}:{text:text.slice(0,1800),preset,id:request.id,background:request.background}),signal:request.controller.signal}).then(blob=>blob.arrayBuffer()).finally(()=>requests.delete(request));
  },
  cancel(){for(const request of requests){if(!request.background){request.controller.abort();if(!request.cloud)window.JarvisBridge.api('/api/natural-voice/cancel',{method:'POST',body:JSON.stringify({id:request.id})}).catch(()=>{});requests.delete(request);}}},
  destroy(){for(const request of requests)request.controller.abort();requests.clear();}
 };
})();

/* Voice IDs are provider references, not downloadable voices or authentication. */
(()=>{
 const form=document.getElementById('settings-form'),test=document.getElementById('voice-choice-test');if(!form||!test)return;
 const feedback=document.getElementById('voice-choice-status'),reference=document.getElementById('voice-choice-id'),engine=document.getElementById('voice-engine');
 engine.addEventListener('change',()=>{reference.value=engine.value==='natural'?'thorsten':form.elements.namedItem('elevenlabs_voice_id').value;});
 reference.addEventListener('input',()=>{if(reference.value.trim().toLowerCase()!=='thorsten')form.elements.namedItem('elevenlabs_voice_id').value=reference.value.trim();});
 async function select(naturalOnly=false,preview=true){
  const bridge=window.JarvisBridge;if(!bridge)throw Error('Jarvis ist noch nicht bereit.');
  const id=naturalOnly?'thorsten':reference.value.trim(),local=id.toLowerCase()==='thorsten';
  if(!id)throw Error('Bitte die Stimmkennung eingeben. Die lokale Stimme heißt thorsten.');
  if(!local&&!form.elements.namedItem('elevenlabs_enabled').checked)throw Error('Für ElevenLabs musst du die Online-Sprachausgabe ausdrücklich freigeben. Thorsten bleibt ohne Freigabe verfügbar.');
  if(!local&&!/^[A-Za-z0-9_-]{1,100}$/.test(id))throw Error('Bitte eine gültige ElevenLabs-Voice-ID eingeben, keine URL und keinen API-Schlüssel.');
  if(!local){const current=await bridge.api('/api/status');if(!current.providers?.elevenlabs_configured)throw Error('Für diese Voice-ID fehlt der ElevenLabs-API-Schlüssel. Unten verdeckt hinterlegen oder thorsten wählen. Es wurde kein Hörprobenaufruf gesendet.');}
  bridge.stopAudio();if(preview)await bridge.prepareAudio();
  await bridge.api('/api/settings',{method:'PUT',body:JSON.stringify(local?{voice_engine:'natural',elevenlabs_enabled:false,voice_enabled:true}:{voice_engine:'elevenlabs',elevenlabs_enabled:true,elevenlabs_voice_id:id,voice_enabled:true})});
  engine.value=local?'natural':'elevenlabs';reference.value=local?'thorsten':id;form.elements.namedItem('elevenlabs_enabled').checked=!local;
  await bridge.refreshStatus();feedback.textContent=!preview?(local?'Thorsten ist für kommende Antworten aktiviert.':'Deine ID-Stimme ist für kommende Antworten aktiviert. Es wurde keine Hörprobe angefordert.'):(local?'Thorsten ausgewählt. Die Hörprobe wird lokal erzeugt.':'ElevenLabs ausgewählt. Diese Hörprobe sendet den Beispieltext an den Anbieter und zählt zu dessen Kontingent.');
  if(!preview)return;
  const played=await bridge.speak('Zu Ihren Diensten, Sir. Womit beginnen wir?',{force:true});
  if(!played)feedback.textContent='Die Stimme ist gespeichert, aber es wurde noch kein Ton bestätigt. Prüfe den angezeigten Audiohinweis; es wird nicht automatisch auf eine andere Stimme gewechselt.';
 }
 const activate=document.getElementById('voice-choice-activate');activate.onclick=async()=>{activate.disabled=true;feedback.textContent='Speichere die Stimmenauswahl …';try{await select(false,false);}catch(e){feedback.textContent=e.message;}finally{activate.disabled=false;}};
 test.onclick=async()=>{test.disabled=true;feedback.textContent='Prüfe die ausdrücklich gewählte Stimme …';try{await select();}catch(e){feedback.textContent=e.message;}finally{test.disabled=false;}};
 const prompt='Suche öffentlich zugängliche ElevenLabs-Stimmen für Deutsch mit ruhigem, tiefem, klarem und leicht futuristischem Charakter. Keine Nachahmung eines konkreten Filmsynchronsprechers. Antworte pro Stimme nur mit überprüfter Voice-ID und offiziellem Hörproben-Link. Nutze aktuelle offizielle Anbieterquellen. Erfinde keine IDs oder Links. Behaupte keine Kostenfreiheit oder Freigabe für mein Konto. Wenn du keine Kennung prüfen kannst, antworte nur: Keine verifizierte Voice-ID gefunden.';
 document.getElementById('voice-choice-prompt').onclick=async()=>{try{await navigator.clipboard.writeText(prompt);feedback.textContent='Prompt kopiert. Die Prüfung und Hörprobe erfolgen beim jeweiligen Anbieter.';}catch(_){const out=document.getElementById('voice-choice-prompt-text');out.textContent=prompt;out.hidden=false;feedback.textContent='Kopieren wurde blockiert. Du kannst den angezeigten Prompt markieren und kopieren.';}};
 const local=document.getElementById('voice-choice-thorsten');local.onclick=async()=>{local.disabled=true;try{await select(true);}catch(e){feedback.textContent=e.message;}finally{local.disabled=false;}};
})();
