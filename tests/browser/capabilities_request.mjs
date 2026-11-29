import assert from 'node:assert/strict';
globalThis.window={};globalThis.document={createElement:()=>({}),head:{append(){}},querySelector:()=>null};
const {requested}=await import('../../frontend/capabilities.js');
for(const text of ['Was kann ich machen?','Jarvis, was kann ich machen?','Was kannst du alles?','Zeig mir deine Funktionen','Java, was könnte ich hier tun?'])assert.equal(requested(text),true,text);
for(const text of ['Was kann ein Roboterarm machen?','Was kann ich aus Holz bauen?','Erstelle eine Website','Öffne Sprachnachrichten'])assert.equal(requested(text),false,text);
console.log('PASS: capability guide catches general questions, leaves actual tasks and object questions to existing routes.');
