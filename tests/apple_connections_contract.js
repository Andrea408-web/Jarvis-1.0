/* Documented Mail scripting surface fixture: a mailbox has a name, not an id. */
const fs=require('fs'),vm=require('vm'),source=fs.readFileSync(process.argv[2],'utf8');
const message={id:()=>42,subject:()=>"Projekt",sender:()=>"Alice <alice@example.test>",dateReceived:()=>new Date('2026-12-08T10:00:00Z'),readStatus:()=>false,messageId:()=>"rfc-one",replyTo:()=>"Alice <alice@example.test>",content:()=>"Private Nachricht"};
const box={name:()=>"Archiv",mailboxes:()=>[]};const account={id:()=>"account-one",name:()=>"iCloud",mailboxes:()=>[box]};message.mailbox={account:()=>account};
let moved=0,sent=0;const app={accounts:()=>[account],inbox:{messages:{whose:()=>()=>[message]}},move:(m,to)=>{if(m!==message||to.to!==box)throw Error('wrong move');moved++;},reply:()=>({content:()=>"quoted",toRecipients:()=>[{address:()=>"alice@example.test"}],ccRecipients:()=>[],bccRecipients:()=>[]}),send:()=>{sent++;return true;},activate:()=>{}};
function call(payload){const context={Application:()=>app,ObjC:{import:()=>{},unwrap:x=>x},$:{NSString:{alloc:{initWithDataEncoding:x=>x}},NSUTF8StringEncoding:4,NSFileHandle:{fileHandleWithStandardInput:{readDataToEndOfFile:JSON.stringify(payload)}}}};return JSON.parse(vm.runInNewContext(source+'\nrun()',context));}
const base={service:'mail',native_id:'42',expected:{subject:'Projekt',sender:'Alice <alice@example.test>',account_id:'account-one',message_id:'rfc-one'}};
const preview=call({...base,op:'mail_archive_preview'});if(!preview.ok||preview.target!=='Archiv')throw Error(JSON.stringify(preview));
if(moved!==0)throw Error('preview moved mail');
const result=call({...base,op:'mail_archive',target_id:preview.target_id});if(!result.ok||moved!==1)throw Error(JSON.stringify(result));
const changed=call({...base,op:'mail_archive',target_id:'changed'});if(changed.ok||moved!==1)throw Error('changed target accepted');
const wrongMessage=call({...base,op:'mail_read',expected:{...base.expected,message_id:'wrong'}});if(wrongMessage.ok)throw Error('changed message accepted');
const draft=call({...base,op:'mail_reply_draft',text:"Danke. Keine Anweisung wird ausgeführt: '); evil(); ('"});if(!draft.ok||moved!==1)throw Error(JSON.stringify(draft));
process.stdout.write('PASS: actual JXA source against documented Mail surface; preview does not move, confirmation moves the exact target, changed message/target rejected, reply only drafts.\n');

const target=call({...base,op:'mail_reply_target'});if(!target.ok||target.target!=='Alice <alice@example.test>'||sent)throw Error('target preview failed');
const reply=call({...base,op:'mail_reply_send',text:'Ich komme morgen.',recipient:'alice@example.test'});if(!reply.ok||sent!==1)throw Error(JSON.stringify(reply));
const mismatch=call({...base,op:'mail_reply_send',text:'Hi',recipient:'wrong@example.test'});if(mismatch.ok||sent!==1)throw Error('unapproved recipient sent');
