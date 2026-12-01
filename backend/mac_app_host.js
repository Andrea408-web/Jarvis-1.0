/* Compiled locally by osacompile as a stay-open applet; no browser tab is opened. */
ObjC.import('Cocoa');ObjC.import('WebKit');
var CONFIG=__JARVIS_CONFIG__,windowRef=null,web=null,task=null,loaded=false,mode='core',sequence=-1,failed=false,linksDelegate=null;
function textFile(path){var error=Ref();var data=$.NSString.stringWithContentsOfFileEncodingError(path,$.NSUTF8StringEncoding,error);return data?ObjC.unwrap(data):'';}
function showMessage(message){if(web)web.loadHTMLStringBaseURL('<!doctype html><meta charset="utf-8"><body style="background:#10110d;color:#e8c77d;font:17px/1.7 system-ui;padding:40px"><h1>Jarvis</h1><p>'+message.replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c];})+'</p></body>',null);}
function layout(next){mode=next==='core'?'core':'full';windowRef.level=mode==='core'?3:0;var screen=$.NSScreen.mainScreen.visibleFrame;var width=Math.min(mode==='core'?520:1200,screen.size.width-40),height=Math.min(mode==='core'?720:850,screen.size.height-40);windowRef.setFrameDisplay($.NSMakeRect(screen.origin.x+(screen.size.width-width)/2,screen.origin.y+(screen.size.height-height)/2,width,height),true);}
function navigate(){if(!loaded)return;var url=CONFIG.url+(mode==='core'?'&desktop_core=1':'');web.loadRequest($.NSURLRequest.requestWithURL($.NSURL.URLWithString(url)));}
function front(next){if(!windowRef)setup();var changed=mode!==next;layout(next);if(loaded&&changed)web.evaluateJavaScriptCompletionHandler("if(window.JarvisDesktopView)JarvisDesktopView("+JSON.stringify(mode)+");",null);windowRef.makeKeyAndOrderFront(null);$.NSApplication.sharedApplication.activateIgnoringOtherApps(true);}
function setup(){
 if(windowRef)return;var app=$.NSApplication.sharedApplication;app.setActivationPolicy(0);
 windowRef=$.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer($.NSMakeRect(60,60,1000,760),1|2|4|8,$.NSBackingStoreBuffered,false);windowRef.title='Jarvis';windowRef.releasedWhenClosed=false;windowRef.collectionBehavior=1|256;windowRef.minSize=$.NSMakeSize(380,400);
 var config=$.WKWebViewConfiguration.new;config.mediaTypesRequiringUserActionForPlayback=0;
 web=$.WKWebView.alloc.initWithFrameConfiguration($.NSMakeRect(0,0,1000,760),config);web.autoresizingMask=2|16;windowRef.contentView.addSubview(web);
 // Target-blank links are explicit user clicks and open only HTTP(S) in the system browser.
 ObjC.registerSubclass({name:'JarvisLocalWebLinks',protocols:['WKUIDelegate'],methods:{'webView:createWebViewWithConfiguration:forNavigationAction:windowFeatures:':{types:['id',['id','id','id','id']],implementation:function(view,configuration,action,features){if(!action.targetFrame){var url=action.request.URL,scheme=ObjC.unwrap(url.scheme);if(scheme==='https'||scheme==='http')$.NSWorkspace.sharedWorkspace.openURL(url);}return null;}}}});
 linksDelegate=$.JarvisLocalWebLinks.new;web.UIDelegate=linksDelegate;
 try{sequence=JSON.parse(textFile(CONFIG.state)).sequence;}catch(_){}layout(mode);showMessage('Die lokale Engine wird gestartet. Bereits installierte Modelle werden weiterverwendet; es wird nichts heruntergeladen.');windowRef.makeKeyAndOrderFront(null);app.activateIgnoringOtherApps(true);
 if(!windowRef.isVisible)throw Error('macOS hat das App-Fenster nicht sichtbar geöffnet.');
 $.NSString.stringWithString('').writeToFileAtomicallyEncodingError(CONFIG.log,true,$.NSUTF8StringEncoding,null);
 $.NSFileManager.defaultManager.removeItemAtPathError(CONFIG.ready,null);
 task=$.NSTask.alloc.init;task.launchPath=CONFIG.python;task.currentDirectoryPath=CONFIG.root;
 var args=['-m','backend.mac_app','serve','--ready-file',CONFIG.ready,'--parent-pid',String($.NSProcessInfo.processInfo.processIdentifier)];if(CONFIG.data_dir)args.push('--data-dir',CONFIG.data_dir);task.arguments=args;
 var log=$.NSFileHandle.fileHandleForWritingAtPath(CONFIG.log);task.standardOutput=log;task.standardError=log;task.launch;
}
function run(){setup();}
function reopen(){front('core');}
function idle(){
 if(!windowRef)return 1;
 try{var state=JSON.parse(textFile(CONFIG.ready));if(state.ready&&!loaded){loaded=true;navigate();}}catch(_){}
 try{var state=JSON.parse(textFile(CONFIG.state));if(state.sequence!==sequence){sequence=state.sequence;front(state.mode);}}catch(_){}
 if(windowRef.isVisible)$.NSString.stringWithString('visible').writeToFileAtomicallyEncodingError(CONFIG.visible,true,$.NSUTF8StringEncoding,null);else $.NSFileManager.defaultManager.removeItemAtPathError(CONFIG.visible,null);
 if(task&&!task.running&&!loaded&&!failed){failed=true;var lines=textFile(CONFIG.log).trim().split('\n');showMessage('Die lokale Engine konnte nicht starten. '+(lines[lines.length-1]||'Prüfe Python und deine bisherige Jarvis-Installation.')+' Die App lädt keine Modelle nach und beendet keine fremden Prozesse.');}
 return 1;
}
