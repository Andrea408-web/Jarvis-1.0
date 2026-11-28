/* Authorization codes are exchanged server-side and never messaged to the opener. */
try{history.replaceState(null,'','/api/spotify/callback');if(window.opener){window.opener.postMessage({type:'jarvis-spotify-finished',ok:document.body.dataset.result==='ok'},'*');if(document.body.dataset.result==='ok')window.close();}}catch(_){}
