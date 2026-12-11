/* Native opt-in on-device speech. No recording files, cloud fallback or Voice Control. */
function JarvisNativeVoice(config, onWake, onCommand) {
 var engine=null,recognizer=null,request=null,recognition=null,permission='unknown',generation=0,enabled=false,failed=false,commandMode=false,partial='',changed=0,next=0,retries=0,lastStatus='',actor='jarvis',began=0,followupUntil=0;
 function write(state,message){var value={enabled:enabled,state:state,message:message,local_only:true};var encoded=JSON.stringify(value);if(encoded===lastStatus)return;lastStatus=encoded;$.NSString.stringWithString(encoded).writeToFileAtomicallyEncodingError(config.voice_status,true,$.NSUTF8StringEncoding,null);}
 function stop(){generation++;if(engine){try{engine.stop;engine.inputNode.removeTapOnBus(0);}catch(_){}engine=null;}if(request){try{request.endAudio;}catch(_){}request=null;}if(recognition){try{recognition.cancel;}catch(_){}recognition=null;}partial='';}
 function fail(message){stop();failed=true;write('error',message);}
 function authorize(){
  permission='requesting';write('permission','Erlaube Jarvis Mikrofon und Spracherkennung in der macOS-Abfrage.');
  try{ObjC.import('Speech');ObjC.import('AVFoundation');
   $.AVCaptureDevice.requestAccessForMediaTypeCompletionHandler($.AVMediaTypeAudio,function(granted){if(!granted){permission='denied';fail('Mikrofon nicht freigegeben. Datenschutz & Sicherheit → Mikrofon → Jarvis prüfen.');return;}
    $.SFSpeechRecognizer.requestAuthorization(function(status){if(Number(status)!==3){permission='denied';fail('Spracherkennung nicht freigegeben. Datenschutz & Sicherheit → Spracherkennung → Jarvis prüfen.');return;}permission='granted';next=Date.now()+250;});
   });
  }catch(_){permission='denied';fail('Native Spracherkennung ist auf diesem Mac nicht verfügbar. Es wird kein Ersatzdienst gestartet.');}
 }
 function text(value){try{return ObjC.unwrap(value.bestTranscription.formattedString);}catch(_){return '';}}
 function start(){
  var current=++generation;began=Date.now();
  try{
   recognizer=$.SFSpeechRecognizer.alloc.initWithLocale($.NSLocale.alloc.initWithLocaleIdentifier('de-DE'));
   if(!recognizer||!recognizer.isAvailable||!recognizer.supportsOnDeviceRecognition){fail('Deutsche Offline-Spracherkennung ist auf diesem Mac nicht verfügbar. Kein Audio wird online gesendet. Die Texteingabe bleibt nutzbar.');return;}
   recognizer.queue=$.NSOperationQueue.mainQueue;request=$.SFSpeechAudioBufferRecognitionRequest.new;request.requiresOnDeviceRecognition=true;request.shouldReportPartialResults=true;
   var audioRequest=request;engine=$.AVAudioEngine.new;var input=engine.inputNode,format=input.outputFormatForBus(0);
   if(Number(format.channelCount)<1)throw Error('Kein Mikrofon');
   input.installTapOnBusBufferSizeFormatBlock(0,1024,format,function(buffer,when){if(current===generation&&audioRequest)audioRequest.appendAudioPCMBuffer(buffer);});
   recognition=recognizer.recognitionTaskWithRequestResultHandler(request,function(result,error){if(current!==generation)return;if(result){var value=text(result);if(value!==partial){partial=value;changed=Date.now();retries=0;}if(!commandMode&&/^hey[ ,]*(?:jarvis|javis|qwen|gwen|quen)\b/i.test(value)){actor=/^hey[ ,]*(?:qwen|gwen|quen)\b/i.test(value)?'qwen':'jarvis';stop();commandMode=true;followupUntil=0;next=Date.now()+1600;onWake(actor);return;}if(result.isFinal){var done=partial;stop();next=Date.now()+500;if(commandMode&&done.trim()){if(/^(?:ruhemodus|schlafmodus|nicht mehr zuhören)[.! ]*$/i.test(done.trim()))commandMode=false;else{followupUntil=0;onCommand(done);}}return;}}
    if(error){stop();next=Date.now()+1500;retries++;if(retries>=3)fail('Die native Spracherkennung wurde wiederholt unterbrochen. Mikrofon prüfen und Hey Jarvis einmal aus- und einschalten.');}
   });
   engine.prepare;var error=Ref();if(!engine.startAndReturnError(error))throw Error('Audioengine');write(commandMode?'listening':'wake',commandMode?'Ich höre zu. Sage Ruhemodus zum Beenden des Gesprächs.':'Warte auf Hey Jarvis oder Hey Qwen · lokal auf diesem Mac.');
  }catch(_){fail('Das Mikrofon konnte nicht gestartet werden. Prüfe macOS-Mikrofonfreigabe und das Eingabegerät.');}
 }
 function tick(state){
  var requested=false;try{requested=JSON.parse(textFile(config.voice_prefs)).enabled===true;}catch(_){}
  if(requested!==enabled){enabled=requested;stop();failed=false;retries=0;commandMode=false;followupUntil=0;if(enabled){permission='unknown';authorize();}else write('off','Hey Jarvis ist ausgeschaltet. Das native Mikrofon ist gestoppt.');}
  if(!enabled||failed||permission!=='granted')return;
  if(!state||state.busy||state.speaking||state.browserMic||state.blocked){stop();next=Date.now()+500;write('paused','Mikrofon pausiert während Ausgabe oder laufender Aktion.');return;}
  if(followupUntil&&Date.now()>=followupUntil){stop();commandMode=false;followupUntil=0;next=Date.now()+500;}
  if(commandMode&&!state.visible&&Date.now()>=followupUntil){stop();commandMode=false;next=Date.now()+500;}
  if(commandMode&&partial&&Date.now()-changed>1600){var done=partial;stop();next=Date.now()+700;if(/^(?:ruhemodus|schlafmodus|nicht mehr zuhören)[.! ]*$/i.test(done.trim())){commandMode=false;write('wake','Gespräch beendet. Warte auf Hey Jarvis.');}else{followupUntil=0;onCommand(done);}return;}
  if(engine&&Date.now()-began>55000){stop();next=Date.now()+500;}
  if(!engine&&Date.now()>=next)start();
 }
 return {beginConversation:function(){if(!enabled||failed||permission!=='granted')return false;stop();commandMode=true;followupUntil=Date.now()+60000;next=Date.now()+500;return true;},interacting:function(){return commandMode||Boolean(partial)&&Date.now()-changed<3000;},tick:tick,stop:function(){enabled=false;stop();write('off','Native Spracherkennung beendet.');}};
}
