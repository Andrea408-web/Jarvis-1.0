/* Original local renderer. Mouth movement follows measured audio energy, not generated visemes. */
const css=document.createElement('link');css.rel='stylesheet';css.href='/qwen-mode.css';document.head.append(css);
let canvas=null,frame=null,lastPaint=0,switching=false;
const clamp=x=>Math.max(0,Math.min(1,Number(x)||0));
function activity(options={}){const b=window.JarvisBridge,interaction=b?.interaction?.()||{},voice=b?.voiceActivity?.()||{};const job=window.JarvisDual?.activity?.();const activeJob=job&&['queued','running'].includes(job.status)&&job.actor==='qwen';let state=options.state||options.phase||(interaction.recording?'listening':voice.speaking&&voice.actor==='qwen'?'speaking':activeJob?job.phase:interaction.mode==='speaking'?'analysing':interaction.busy?'working':'idle');if(options.working)state='working';if(options.speaking)state='speaking';if(options.listening)state='listening';const speaking=state==='speaking';return {state,level:speaking?clamp(options.level??voice.level):0};}
function robot(target,time=0,options={}){
 const {state,level}=activity(options);
 window.HUDCore?.draw(target,time,{mode:'qwen-core',working:['working','planning','reviewing','analysing','tool_running','tool_selection'].includes(state),speaking:state==='speaking'});
 const c=target.getContext('2d');if(!c)return;const scale=Math.min(target.width,target.height)/600;
 c.save();c.translate(target.width/2,target.height/2);c.scale(scale,scale);
 const live=state==='listening'||state==='speaking',radius=50+(live?level*12:0);
 const light=c.createRadialGradient(0,0,1,0,0,radius);light.addColorStop(0,'#ffffff');light.addColorStop(.28,'#f1e4ff');light.addColorStop(.56,'#bc8affb0');light.addColorStop(1,'#7943df00');c.fillStyle=light;c.fillRect(-radius,-radius,radius*2,radius*2);
 c.strokeStyle=live?'#eee0ff':'#bc8aff66';c.lineWidth=live?2:1;c.beginPath();c.arc(0,0,47+(state==='speaking'?level*5:0),0,Math.PI*2);c.stroke();c.restore();
}
function animate(time){if(window.JarvisAssistantCore&&document.body.classList.contains('assistant-unified')){frame=null;return;}if(!document.body.classList.contains('qwen-mode')||document.hidden){frame=null;return;}if(time-lastPaint>32){lastPaint=time;if(canvas)robot(canvas,time);}frame=requestAnimationFrame(animate);}
function sync(){const b=window.JarvisBridge;if(!b)return;const selected=b.getSettings().assistant_identity==='qwen';if(selected&&document.body.classList.contains('astra-mode'))window.JarvisAstra?.deactivate();document.body.classList.toggle('qwen-mode',selected);if(!canvas){const host=document.getElementById('reactor');if(host){canvas=document.createElement('canvas');canvas.id='qwen-robot';canvas.width=600;canvas.height=600;canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Qwen: violetter Energiekern');host.append(canvas);}}if(canvas)canvas.hidden=!selected;const brand=document.querySelector('.brand>div');if(brand?.firstChild){if(selected)brand.firstChild.nodeValue='Q.W.E.N.';else if(brand.firstChild.nodeValue==='Q.W.E.N.')brand.firstChild.nodeValue=document.body.classList.contains('astra-mode')?'A.S.T.R.A.':'J.A.R.V.I.S.';}const caption=document.querySelector('.core-top .eyebrow');if(caption)caption.textContent=selected?'QWEN / LOCAL INTELLIGENCE':document.body.classList.contains('astra-mode')?'ASTRA / ENERGIEKERN':'JARVIS / ENERGIEKERN';const button=document.getElementById('qwen-switch');if(button){button.textContent='QWEN MODE';button.setAttribute('aria-pressed',String(selected));}if(selected&&!frame)frame=requestAnimationFrame(animate);if(!selected&&frame){cancelAnimationFrame(frame);frame=null;}window.dispatchEvent(new CustomEvent('jarvis:visual-mode',{detail:{mode:selected?'qwen':'jarvis'}}));}
function transition(){sync();window.JarvisAssistantCore?.transitionTo('qwen');}
async function select(mode='qwen'){
 const bridge=window.JarvisBridge;if(!bridge||switching)return false;
 if(bridge.interaction()?.busy){bridge.message('notice','Warte bitte auf die laufende Antwort oder stoppe den Auftrag, bevor du die Ansicht wechselst.');return false;}
 const previous=window.JarvisDual?.activeMode?.()||bridge.getSettings().assistant_identity;
 switching=true;try{
  const result=await bridge.api('/api/assistant-mode',{method:'POST',body:JSON.stringify({mode})});
  await window.JarvisAstra?.deactivate?.();window.JarvisDual?.setMode(mode);bridge.setAssistantMode?.(mode);
  sync();bridge.refreshStatus();window.JarvisAssistantCore?.transitionTo(mode);
  bridge.message('notice',result.reply);return true;
 }catch(error){if(['jarvis','qwen','dual'].includes(previous))window.JarvisDual?.setMode(previous);bridge.message('error',error.message);return false;}finally{switching=false;}
}
function request(text){return /^(?:(?:hey|hallo)[, ]+)?(?:(?:jarvis|astra|aeris)[, :]+)?(?:(?:bitte )?(?:wechsle|wechsel(?:e)?|werde|schalte|aktiviere|öffne)(?: bitte)?(?: die verbindung)?(?: zu| auf| den| in den)?\s+)(?:qwen|quen|quwen|gwen|kwen)(?:[- ](?:modus|mode|ansicht))?[.! ]*$/i.test(String(text).trim());}
window.JarvisQwen={apply:transition,draw:robot,activity,select,request};window.addEventListener('jarvis:settings',sync);window.addEventListener('astra:identity',sync);document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync();});
const host=document.querySelector('.topbar');if(host){const b=document.createElement('button');b.id='qwen-switch';b.type='button';b.className='secondary-button';b.textContent='QWEN MODE';b.onclick=()=>select('qwen');host.append(b);}if(window.JarvisBridge)JarvisBridge.ready.then(sync);else addEventListener('jarvis:ready',sync,{once:true});
