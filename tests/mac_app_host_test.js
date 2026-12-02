/* Exercise the real host recovery state machine with a fake Cocoa/WebKit boundary. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let now=1000,classes={},opened=[],requests=[],evaluations=[];
const dollar={NSURL:{URLWithString:x=>x},NSURLRequest:{requestWithURL:x=>x},NSWorkspace:{sharedWorkspace:{openURL:x=>opened.push(x)}}};
const context=vm.createContext({ObjC:{import(){},unwrap:x=>x,registerSubclass(spec){classes[spec.name]=spec;dollar[spec.name]={new:{}};}},$:dollar,Date:{now:()=>now},Ref:()=>({})});
vm.runInContext(fs.readFileSync('backend/mac_app_host.js','utf8').replace('__JARVIS_CONFIG__',JSON.stringify({url:'http://localhost:8765/index.html?native_app=1'})),context);
context.web={hidden:true,loadRequest:x=>requests.push(x),evaluateJavaScriptCompletionHandler:(js,callback)=>evaluations.push(callback)};
context.messageLabel={hidden:false};context.statusLabel={};context.registerDelegates();
const navigation=classes.JarvisLocalNavigation.methods,actions=classes.JarvisLocalActions.methods;
assert(context.web.navigationDelegate);assert(context.web.UIDelegate);
// No rendering request before the engine is ready; the native status stays visible.
context.navigate();assert.equal(requests.length,0);assert.match(context.messageLabel.stringValue,/startet noch/);
context.loaded=true;context.navigate();assert.equal(requests[0],'http://localhost:8765/index.html?native_app=1');assert.equal(context.web.hidden,false);assert.equal(context.messageLabel.hidden,false);
context.checkPage();evaluations.shift()(false,null);assert.equal(context.web.hidden,false);assert.equal(context.messageLabel.hidden,false);
context.checkPage();evaluations.shift()(1,null);assert.equal(context.web.hidden,false);assert.equal(context.messageLabel.hidden,true);
// Local connection/ATS failures cannot leave the user staring at a white view.
navigation['webView:didFailProvisionalNavigation:withError:'].implementation(null,null,{code:-1022,localizedDescription:'Local HTTP denied'});
assert.equal(context.web.hidden,true);assert.match(context.messageLabel.stringValue,/Local HTTP denied/);
assert.equal(opened.length,0);actions['browser:'].implementation(null);assert.deepEqual(opened,['http://localhost:8765/index.html?native_app=1']);
actions['retry:'].implementation(null);assert.equal(requests.length,2);assert.equal(context.failed,false);
// Cancelled old loads do not fail a freshly requested page.
navigation['webView:didFailProvisionalNavigation:withError:'].implementation(null,null,{code:-999,localizedDescription:'cancelled'});assert.equal(context.failed,false);
// Watchdog still fires if WebKit never calls back; stale callbacks cannot reveal it.
context.checkPage();const stale=evaluations.shift();now+=31000;context.checkPage();assert.equal(context.failed,true);assert.match(context.messageLabel.stringValue,/nicht rechtzeitig/);stale(true,null);assert.equal(context.web.hidden,true);
context.navigate();context.checkPage();const old=evaluations.shift();context.navigate();old(true,null);assert.equal(context.messageLabel.hidden,false);context.checkPage();evaluations.shift()(true,null);assert.equal(context.web.hidden,false);
navigation['webViewWebContentProcessDidTerminate:'].implementation(null);assert.equal(context.web.hidden,true);assert.match(context.messageLabel.stringValue,/WebKit/);assert.equal(opened.length,1);
console.log('PASS: native recovery messages, local URL, startup gate, successful render, ATS/load error, explicit retry/browser, cancellation, hung/stale callbacks and renderer crash. Cocoa/WebKit boundary simulated.');
