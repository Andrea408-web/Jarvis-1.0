"""One output track containing genuine Thorsten (80%) and Karlsson (20%)."""
import threading
from .voice_mix import decode,encode,mix,speech_text
from .providers import ProviderError
from .qwen_voice import speaker

class DualVoice:
    def __init__(self,app):
        self.app=app;self.events={};self.lock=threading.Lock();self.waiters=threading.BoundedSemaphore(2)

    def cancel(self,request_id):
        if not isinstance(request_id,str) or not 1<=len(request_id)<=80:raise ValueError('Ungültige Sprachkennung.')
        with self.lock:
            event=self.events.get(request_id)
            if event:event.set()
        self.app.natural_voice.cancel(request_id);speaker(self.app).cancel(request_id)
        return {'ok':True}

    def synthesize(self,text,preset='jarvis',request_id=None,background=False):
        if not isinstance(text,str) or not 1<=len(text.strip())<=1800:raise ValueError('Bitte 1 bis 1.800 Zeichen zum Vorlesen angeben.')
        if not isinstance(preset,str) or preset not in {'jarvis','clear','system'} or type(background) is not bool or request_id is not None and (not isinstance(request_id,str) or not 1<=len(request_id)<=80):raise ValueError('Ungültige Sprachoptionen.')
        if not self.waiters.acquire(blocking=False):raise ProviderError('Die Dual-Sprachwarteschlange ist voll.',429)
        event=threading.Event()
        if request_id and not background:
            with self.lock:self.events[request_id]=event
        try:
            output=[];remaining=text.strip()
            while remaining:
                cut=len(remaining) if len(remaining)<=350 else remaining.rfind(' ',0,350)
                if cut<1:cut=min(350,len(remaining))
                part=remaining[:cut];remaining=remaining[cut:].strip()
                if event.is_set():raise ValueError('Sprachausgabe gestoppt.')
                primary=self.app.natural_voice.synthesize(speech_text(part),preset,request_id=request_id,background=background)
                if event.is_set():raise ValueError('Sprachausgabe gestoppt.')
                secondary=speaker(self.app).synthesize(part,preset,request_id=request_id,background=background)
                waveform,rate=decode(mix(primary,secondary,event));output.extend(waveform)
                if remaining:output.extend([0.]*round(rate*.06))
            return encode(output,rate)
        finally:
            if request_id:
                with self.lock:self.events.pop(request_id,None)
            self.waiters.release()
