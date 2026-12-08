/* Explicit wake delivered by Jarvis.app / macOS Voice Control, never a hidden listener. */
(() => {
 let running=false,last=0;
 async function activate(){if(running||Date.now()-last<2000)return false;running=true;last=Date.now();try{await window.JarvisBridge.ready;window.JarvisDesktopView?.('main');await window.JarvisWakeWords.activate({assistant:'jarvis',text:''});return true;}catch(error){window.JarvisBridge?.message('error',error.message);return false;}finally{running=false;}}
 window.JarvisMacWake={activate};
})();
