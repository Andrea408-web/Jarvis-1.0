/* Local stay-open Mac app. Loading/recovery controls are native, independent of WebKit. */
ObjC.import('Cocoa');ObjC.import('WebKit');
var CONFIG=__JARVIS_CONFIG__,windowRef=null,web=null,task=null,loaded=false,mode='main',sequence=-1,failed=false,linksDelegate=null,navigationDelegate=null,actions=null,statusLabel=null,messageLabel=null,pageDeadline=0,probePending=false,loadGeneration=0,startupDeadline=0,wakePending=false,wakeProbe=false;
/*__JARVIS_NATIVE_VOICE__*/
var nativeVoice=null,nativeProbe=false,nativeState=null,wakeActor='jarvis';
function textFile(path){var error=Ref();var data=$.NSString.stringWithContentsOfFileEncodingError(path,$.NSUTF8StringEncoding,error);return data?ObjC.unwrap(data):'';}
function showMessage(message){if(statusLabel)statusLabel.stringValue=message;if(messageLabel){messageLabel.stringValue='Jarvis\n\n'+message+'\n\nOben kannst du erneut laden oder die lokale Oberfläche im Browser öffnen.';messageLabel.hidden=false;}}

function loadError(message){failed=true;probePending=false;pageDeadline=0;showMessage(message);if(web)web.hidden=true;}
function errorText(error){try{return ObjC.unwrap(error.localizedDescription)||'Unbekannter WebKit-Ladefehler.';}catch(_){return 'Unbekannter WebKit-Ladefehler.';}}
function layout(next){mode=next==='core'?'core':next==='full'?'full':'main';windowRef.level=mode==='core'?3:0;var screen=$.NSScreen.mainScreen.visibleFrame;var width=Math.min(mode==='core'?520:1200,screen.size.width-40),height=Math.min(mode==='core'?720:850,screen.size.height-40);windowRef.setFrameDisplay($.NSMakeRect(screen.origin.x+(screen.size.width-width)/2,screen.origin.y+(screen.size.height-height)/2,width,height),true);}
function navigate(){if(!loaded){showMessage('Die lokale Engine startet noch. Es wird nichts heruntergeladen.');return;}loadGeneration++;failed=false;probePending=false;web.hidden=false;pageDeadline=Date.now()+30000;showMessage('Die lokale Jarvis-Oberfläche wird geladen …');var url=CONFIG.url+(mode==='core'?'&desktop_core=1':'');web.loadRequest($.NSURLRequest.requestWithURL($.NSURL.URLWithString(url)));}
function checkPage(){if(!loaded||failed||!pageDeadline)return;if(Date.now()>pageDeadline){loadError('Die Jarvis-Oberfläche hat nicht rechtzeitig geantwortet. Nutze „Erneut laden“ oder „Im Browser öffnen“.');return;}if(probePending)return;probePending=true;var generation=loadGeneration;web.evaluateJavaScriptCompletionHandler("Boolean(document.getElementById('chat-input')&&window.JarvisBridge&&Object.keys(JarvisBridge.getSettings()).length)",function(result,error){if(generation!==loadGeneration||failed)return;probePending=false;if(error)return;var ready=false;try{ready=Boolean(ObjC.unwrap(result));}catch(_){}if(ready){pageDeadline=0;web.hidden=false;messageLabel.hidden=true;statusLabel.stringValue='Jarvis · lokale Oberfläche bereit';}});}
function front(next){if(!windowRef)setup();layout(next);if(loaded&&!failed)web.evaluateJavaScriptCompletionHandler("if(window.JarvisDesktopView)JarvisDesktopView("+JSON.stringify(mode)+");",null);windowRef.makeKeyAndOrderFront(null);$.NSApplication.sharedApplication.activateIgnoringOtherApps(true);}
function registerDelegates(){
 ObjC.registerSubclass({name:'JarvisLocalWebLinks',protocols:['WKUIDelegate'],methods:{'webView:createWebViewWithConfiguration:forNavigationAction:windowFeatures:':{types:['id',['id','id','id','id']],implementation:function(view,configuration,action,features){if(!action.targetFrame){var url=action.request.URL,scheme=ObjC.unwrap(url.scheme);if(scheme==='https'||scheme==='http')$.NSWorkspace.sharedWorkspace.openURL(url);}return null;}}}});
 ObjC.registerSubclass({name:'JarvisLocalNavigation',protocols:['WKNavigationDelegate'],methods:{
  'webView:didFailProvisionalNavigation:withError:':{types:['void',['id','id','id']],implementation:function(view,navigation,error){if(Number(error.code)!==-999)loadError('Die lokale Seite konnte nicht geöffnet werden: '+errorText(error));}},
  'webView:didFailNavigation:withError:':{types:['void',['id','id','id']],implementation:function(view,navigation,error){if(Number(error.code)!==-999)loadError('Die lokale Seite konnte nicht geladen werden: '+errorText(error));}},
  'webViewWebContentProcessDidTerminate:':{types:['void',['id']],implementation:function(view){loadError('WebKit hat den Inhalt beendet. Bitte „Erneut laden“ wählen. Deine Jarvis-Daten bleiben erhalten.');}}
 }});
 ObjC.registerSubclass({name:'JarvisLocalActions',superclass:'NSObject',methods:{
  'retry:':{types:['void',['id']],implementation:function(sender){if(loaded)navigate();else showMessage('Die Engine startet noch. Falls sie nicht startet, Jarvis vollständig beenden und neu öffnen.');}},
  'browser:':{types:['void',['id']],implementation:function(sender){$.NSWorkspace.sharedWorkspace.openURL($.NSURL.URLWithString(CONFIG.url));}}
 }});
 linksDelegate=$.JarvisLocalWebLinks.new;navigationDelegate=$.JarvisLocalNavigation.new;actions=$.JarvisLocalActions.new;web.UIDelegate=linksDelegate;web.navigationDelegate=navigationDelegate;
}
function label(rect,size){var field=$.NSTextField.alloc.initWithFrame(rect);field.editable=false;field.selectable=true;field.bordered=false;field.drawsBackground=false;field.font=$.NSFont.systemFontOfSize(size);field.textColor=$.NSColor.colorWithCalibratedRedGreenBlueAlpha(.92,.8,.55,1);return field;}
function setup(){
 if(windowRef)return;var app=$.NSApplication.sharedApplication;app.setActivationPolicy(0);
 windowRef=$.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer($.NSMakeRect(60,60,1000,760),1|2|4|8,$.NSBackingStoreBuffered,false);windowRef.title='Jarvis';windowRef.releasedWhenClosed=false;windowRef.collectionBehavior=1|256;windowRef.minSize=$.NSMakeSize(380,400);windowRef.backgroundColor=$.NSColor.colorWithCalibratedRedGreenBlueAlpha(.06,.065,.05,1);
 var content=windowRef.contentView;
 // A native toolbar and message remain readable even when the web renderer fails.
 var bar=$.NSView.alloc.initWithFrame($.NSMakeRect(0,704,1000,56));bar.autoresizingMask=2|8;content.addSubview(bar);
 statusLabel=label($.NSMakeRect(310,16,670,24),12);statusLabel.autoresizingMask=2;bar.addSubview(statusLabel);
 messageLabel=label($.NSMakeRect(0,0,1000,704),17);messageLabel.autoresizingMask=2|16;messageLabel.drawsBackground=true;messageLabel.backgroundColor=windowRef.backgroundColor;messageLabel.cell.wraps=true;messageLabel.cell.scrollable=false;
 var config=$.WKWebViewConfiguration.new;config.mediaTypesRequiringUserActionForPlayback=0;
 web=$.WKWebView.alloc.initWithFrameConfiguration($.NSMakeRect(0,0,1000,704),config);web.autoresizingMask=2|16;web.hidden=false;content.addSubview(web);content.addSubview(messageLabel);registerDelegates();
 [['Erneut laden','retry:',16,120],['Im Browser öffnen','browser:',148,150]].forEach(function(item){var button=$.NSButton.alloc.initWithFrame($.NSMakeRect(item[2],12,item[3],32));button.title=item[0];button.bezelStyle=1;button.target=actions;button.action=item[1];bar.addSubview(button);});
 try{sequence=JSON.parse(textFile(CONFIG.state)).sequence;}catch(_){}layout(mode);showMessage('Die lokale Engine wird gestartet. Bereits installierte Modelle werden weiterverwendet; es wird nichts heruntergeladen.');windowRef.makeKeyAndOrderFront(null);app.activateIgnoringOtherApps(true);
 if(!windowRef.isVisible)throw Error('macOS hat das App-Fenster nicht sichtbar geöffnet.');
 $.NSString.stringWithString('').writeToFileAtomicallyEncodingError(CONFIG.log,true,$.NSUTF8StringEncoding,null);$.NSFileManager.defaultManager.removeItemAtPathError(CONFIG.ready,null);
 task=$.NSTask.alloc.init;task.launchPath=CONFIG.python;task.currentDirectoryPath=CONFIG.root;
 var args=['-m','backend.mac_app','serve','--ready-file',CONFIG.ready,'--parent-pid',String($.NSProcessInfo.processInfo.processIdentifier)];if(CONFIG.data_dir)args.push('--data-dir',CONFIG.data_dir);task.arguments=args;
 var log=$.NSFileHandle.fileHandleForWritingAtPath(CONFIG.log);task.standardOutput=log;task.standardError=log;task.launch;
}
function safeSetup(){startupDeadline=Date.now()+90000;try{setup();}catch(error){var message='Jarvis konnte das App-Fenster nicht vollständig starten: '+String(error.message||error);showMessage(message);if(windowRef)windowRef.makeKeyAndOrderFront(null);if(!messageLabel){var alert=$.NSAlert.alloc.init;alert.messageText='Jarvis konnte nicht starten';alert.informativeText=message;alert.runModal;}}}
function run(){safeSetup();}
function reopen(){if(!windowRef)safeSetup();if(windowRef)front('main');}
function idle(){
 if(!nativeVoice&&typeof JarvisNativeVoice==='function')nativeVoice=JarvisNativeVoice(CONFIG,function(actor){wakeActor=actor;wakePending=true;front('main');},function(text){if(nativeState&&!nativeState.visible)front('main');if(web)web.evaluateJavaScriptCompletionHandler('if(window.JarvisMacWake){JarvisMacWake.command('+JSON.stringify(text)+');}true;',null);});
 if(nativeVoice){if(nativeState)nativeState.visible=Boolean(windowRef&&windowRef.isVisible&&windowRef.isKeyWindow);nativeVoice.tick(nativeState);if(web&&loaded&&!failed&&!nativeProbe){nativeProbe=true;web.evaluateJavaScriptCompletionHandler('window.JarvisMacWake?JSON.stringify(JarvisMacWake.state()):null',function(value,error){nativeProbe=false;try{nativeState=!error?JSON.parse(ObjC.unwrap(value)):null;if(nativeState&&nativeState.followup&&nativeVoice)nativeVoice.beginConversation();}catch(_){nativeState=null;}});}}
 if(!windowRef)return 1;
 try{var state=JSON.parse(textFile(CONFIG.ready));if(state.ready&&!loaded){loaded=true;navigate();}}catch(error){if(loaded)loadError('Die Oberfläche konnte nicht angefordert werden: '+String(error.message||error));}
 try{var state=JSON.parse(textFile(CONFIG.state));if(state.sequence!==sequence){sequence=state.sequence;front(state.mode);if(state.wake)wakePending=true;}}catch(_){}
 if(windowRef.isVisible)$.NSString.stringWithString('visible').writeToFileAtomicallyEncodingError(CONFIG.visible,true,$.NSUTF8StringEncoding,null);else $.NSFileManager.defaultManager.removeItemAtPathError(CONFIG.visible,null);
 if(!loaded&&!failed&&startupDeadline&&Date.now()>startupDeadline)loadError('Die lokale Engine meldet sich seit 90 Sekunden nicht. Jarvis vollständig beenden und neu öffnen oder den lokalen Start im Terminal prüfen.');
 if(task&&!task.running&&!loaded&&!failed){var lines=textFile(CONFIG.log).trim().split('\n');loadError('Die lokale Engine konnte nicht starten. '+(lines[lines.length-1]||'Prüfe Python und deine bisherige Jarvis-Installation.'));}
 if(web&&loaded&&!failed)web.evaluateJavaScriptCompletionHandler('if(window.JarvisProactive){JarvisProactive.check({nativeIdle:'+String(!nativeVoice||!nativeVoice.interacting())+'});}true;',null);
 checkPage();if(wakePending&&!wakeProbe&&loaded&&!failed&&web&&pageDeadline===0){wakeProbe=true;web.evaluateJavaScriptCompletionHandler("if(window.JarvisMacWake){JarvisMacWake.activate({native:true,assistant:"+JSON.stringify(wakeActor)+"});true;}else false;",function(value,error){wakeProbe=false;if(!error){try{if(ObjC.unwrap(value))wakePending=false;}catch(_){}}});}return 1;
}
