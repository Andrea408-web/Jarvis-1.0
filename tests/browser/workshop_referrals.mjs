import assert from 'node:assert/strict';
import {command,reset} from '../../frontend/workshop-conversation.js';
globalThis.window={JarvisWorkshopPrepare:()=>{throw Error('Retired lab must not open')}};
globalThis.fetch=()=>{throw Error('Retired dialogue must not issue model requests')};
for(const text of ['Was könnte ich bauen?','Ja bitte','Öffne Techniklabor','Ich will eine Lampe bauen']){
 assert.equal(await command(text),null);reset();
}
console.log('PASS: retired lab dialogue cannot intercept chat, confirm opening or issue model requests.');
