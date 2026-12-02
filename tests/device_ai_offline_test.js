/* Real load preflight, with storage/cache boundaries simulated and no model download. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
async function scenario(model,assets,part){
 let reads=0,opens=0;const window={DeviceStore:{get:async()=>model,chunk:async()=>{reads++;return part;}}};
 const context=vm.createContext({window,isSecureContext:true,WebAssembly:{},Worker:function(){},indexedDB:{},crypto:{subtle:{}},caches:{open:async()=>{opens++;return {match:async path=>assets.includes(path.split('/').pop())?{ok:true}:undefined};}},Blob,AbortController,DOMException,console});
 window.WebAssembly=context.WebAssembly;window.Worker=context.Worker;window.indexedDB=context.indexedDB;window.caches=context.caches;
 vm.runInContext(fs.readFileSync('frontend/device-ai.js','utf8'),context);
 try{await window.DeviceAI.load();throw Error('Unexpected successful load');}catch(error){return {message:error.message,reads,opens,loaded:window.DeviceAI.loaded};}
}
(async()=>{
 let r=await scenario(null,[]);assert.match(r.message,/noch keine KI gespeichert/);assert.equal(r.opens,0);
 const model={completed:true,size:12,count:1,id:'saved'};
 r=await scenario({...model,count:900},[]);assert.match(r.message,/KI-Daten sind unvollständig/);assert.equal(r.opens,0);
 r=await scenario(model,['wllama.js','wllama.wasm','compat.js']);assert.match(r.message,/compat.wasm/);assert.match(r.message,/Verbinde den Mac einmal/);assert.equal(r.reads,0);assert.equal(r.loaded,false);
 r=await scenario(model,['wllama.js','wllama.wasm','compat.js','compat.wasm'],new Blob(['short']));assert.match(r.message,/Modellteil fehlt oder ist unvollständig/);assert.equal(r.reads,1);
 console.log('PASS: offline model metadata, missing cached runtime and incomplete model chunks produce actionable errors before import/inference; no downloads or personal-data deletion.');
})().catch(error=>{console.error(error);process.exit(1);});
