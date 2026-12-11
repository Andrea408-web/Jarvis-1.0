/* Explicit wake delivered by Jarvis.app / macOS Voice Control, never a hidden listener. */
(() => {
 let running=false,last=0;
 async function activate(options={}){if(running||Date.now()-last<2000)return false;running=true;last=Date.now();try{await window.JarvisBridge.ready;window.JarvisDesktopView?.('main');if(options.native){await window.JarvisQwen?.select(options.assistant||'jarvis');await window.JarvisBridge.speakUntilEnd('Ich höre, Sir. Was möchtest du erledigen?',{force:true,actor:options.assistant||'jarvis'});}else await window.JarvisWakeWords.activate({assistant:'jarvis',text:''});return true;}catch(error){window.JarvisBridge?.message('error',error.message);return false;}finally{running=false;}}
 window.JarvisMacWake={activate,state:()=>{const s=window.JarvisBridge?.interaction();return {busy:running||!s||s.busy,speaking:s?.mode==='speaking',browserMic:!!s?.recording,visible:!document.hidden,blocked:!!document.querySelector('#mic-dialog[open],#setup-code-dialog[open]')};},command:async text=>{if(running||!text.trim()||window.JarvisBridge.interaction().busy)return false;await window.JarvisBridge.sendMessage(text);return true;}};
})();
