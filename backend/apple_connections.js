/* Fixed Apple Events adapter. Arguments arrive as JSON on stdin, never as code. */
function run() {
 ObjC.import('Foundation');
 const p=JSON.parse(ObjC.unwrap($.NSString.alloc.initWithDataEncoding($.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile,$.NSUTF8StringEncoding)));
 const clean=(v,n)=>String(v==null?'':v).slice(0,n),iso=v=>{if(v==null)return '';try{return new Date(v).toISOString();}catch(e){return '';}};
 const app=Application(p.service==='mail'?'com.apple.mail':p.service==='calendar'?'com.apple.iCal':'com.apple.reminders');
 function account(m){try{return m.mailbox.account();}catch(e){return null;}}
 function mailData(m,body){const a=account(m);return {native_id:String(m.id()),subject:clean(m.subject(),300),sender:clean(m.sender(),400),date:iso(m.dateReceived()),unread:!m.readStatus(),account:a?clean(a.name(),160):'',account_id:a?clean(a.id(),200):'',message_id:clean(m.messageId(),500),...(body?{text:clean(m.content(),10000)}:{})};}
 function mail(){const matches=app.inbox.messages.whose({id:Number(p.native_id)})();if(matches.length!==1)throw Error('Diese Nachricht ist nicht mehr eindeutig im Posteingang. Bitte neu laden.');const m=matches[0],value=mailData(m,false);if(value.message_id!==p.expected.message_id||value.account_id!==p.expected.account_id||value.subject!==p.expected.subject||value.sender!==p.expected.sender)throw Error('Die Nachricht hat sich geändert. Bitte neu auswählen.');return m;}
 function archive(m){const a=account(m);if(!a)throw Error('Kein eindeutiges Mail-Konto für diese Nachricht.');let boxes=a.mailboxes(),all=boxes.slice(0,100);for(const box of boxes.slice(0,40)){try{all=all.concat(box.mailboxes().slice(0,60));}catch(e){}}const choices=all.filter(b=>/^(archive|archiv|all mail|alle nachrichten)$/i.test(String(b.name())));const exact=choices.filter(b=>/^(archive|archiv)$/i.test(String(b.name())));const selected=exact.length===1?exact:choices;if(selected.length!==1)throw Error('Kein eindeutiges Archivfach gefunden. Bitte in Apple Mail archivieren.');return selected[0];}
 try {
  if(p.op==='connect') {
   const entries=p.service==='mail'?app.accounts().map(a=>({name:clean(a.name(),160)})):p.service==='calendar'?app.calendars().map(c=>({name:clean(c.name(),160)})):app.lists().map(l=>({name:clean(l.name(),160)}));
   return JSON.stringify({ok:true,entries:entries.slice(0,30)});
  }
  if(p.op==='mail_list') {
   let messages=app.inbox.messages.whose({readStatus:false})();const count=messages.length;
   return JSON.stringify({ok:true,total:count,items:messages.slice(0,20).map(m=>mailData(m,false))});
  }
  if(p.op==='mail_read')return JSON.stringify({ok:true,item:mailData(mail(),true)});
  if(p.op==='mail_archive_preview'){const m=mail(),box=archive(m);return JSON.stringify({ok:true,target:clean(box.name(),160),target_id:JSON.stringify([String(account(m).id()),String(box.name())])});}
  if(p.op==='mail_archive'){const m=mail(),box=archive(m);if(JSON.stringify([String(account(m).id()),String(box.name())])!==p.target_id)throw Error('Das Archivziel hat sich geändert.');app.move(m,{to:box});return JSON.stringify({ok:true,message:'Apple Mail hat den Verschiebeauftrag ins Archiv angenommen.'});}
  if(p.op==='mail_reply_target'){const m=mail();let target;try{target=clean(m.replyTo(),400).trim();}catch(e){throw Error('Das Antwortziel kann hier nicht sicher gelesen werden. Nutze Antwortentwurf öffnen.');}if(!target)target=clean(m.sender(),400);return JSON.stringify({ok:true,target});}
  if(p.op==='mail_reply_send'){const m=mail(),draft=app.reply(m,{openingWindow:true});const to=draft.toRecipients().map(r=>String(r.address()).trim().toLowerCase());if(to.length!==1||to[0]!==p.recipient.toLowerCase()||draft.ccRecipients().length||draft.bccRecipients().length)throw Error('Der Empfänger stimmt nicht mit der Vorschau überein. Der Entwurf bleibt unversendet.');draft.content=p.text+'\n\n'+draft.content();draft.visible=true;const accepted=app.send(draft);if(accepted===false)throw Error('Mail hat den Versand nicht bestätigt. Bitte dort prüfen.');return JSON.stringify({ok:true,message:'Apple Mail hat den Antwort-Versand angenommen. Die Zustellung ist damit nicht bestätigt.'});}
  if(p.op==='mail_reply_draft'){const draft=app.reply(mail(),{openingWindow:true});draft.content=p.text+'\n\n'+draft.content();draft.visible=true;app.activate();return JSON.stringify({ok:true,message:'Antwortentwurf in Apple Mail geöffnet. Noch nichts versendet.'});}
  if(p.op==='calendar_list') {
   const start=new Date(p.start),end=new Date(p.end);let items=[];
   for(const c of app.calendars().slice(0,30)){const events=c.events.whose({_and:[{startDate:{_greaterThanEquals:start}},{startDate:{_lessThan:end}}]})();for(const e of events.slice(0,60)){items.push({title:clean(e.summary(),300),start:iso(e.startDate()),end:iso(e.endDate()),location:clean(e.location(),300),calendar:clean(c.name(),160)});if(items.length>=120)break;}if(items.length>=120)break;}
   items.sort((a,b)=>a.start.localeCompare(b.start));return JSON.stringify({ok:true,items:items.slice(0,40)});
  }
  if(p.op==='reminders_list') {
   let items=[];for(const list of app.lists().slice(0,30)){for(const r of list.reminders.whose({completed:false})().slice(0,40)){items.push({title:clean(r.name(),300),due:iso(r.dueDate()),list:clean(list.name(),160)});if(items.length>=80)break;}if(items.length>=80)break;}return JSON.stringify({ok:true,items});
  }
  if(p.op==='reminder_create') {
   const list=app.defaultList();if(!list)throw Error('Keine Standardliste in Erinnerungen eingerichtet.');const value={name:p.title};if(p.due)value.dueDate=new Date(p.due);const r=app.Reminder(value);list.reminders.push(r);return JSON.stringify({ok:true,message:'Erinnerung wurde in der Standardliste angelegt.'});
  }
  throw Error('Unbekannte Verbindungsaktion.');
 } catch(e) {return JSON.stringify({ok:false,error:'Die Apple-App konnte den Auftrag nicht bestätigen. Prüfe Einrichtung und Automation-Freigabe. '+clean(e.message,350)});}
}
