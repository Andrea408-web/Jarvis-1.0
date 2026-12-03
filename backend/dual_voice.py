"""One clear dual-mode voice, coloured locally from Qwen's installed voice.

This is a warmer/slower Miro profile, not a neural merger of two speakers.
No overlapping tracks, extra model, external service or additional executable.
"""
import array
import io
import math
import sys
import wave


def colour(data):
    with wave.open(io.BytesIO(data),'rb') as source:
        channels=source.getnchannels();rate=source.getframerate()
        if source.getsampwidth()!=2 or channels not in {1,2} or not 8000<=rate<=96000 or len(data)>16000000:raise ValueError('Die Dual-Stimme benötigt eine gültige PCM-Sprachdatei.')
        samples=array.array('h',source.readframes(source.getnframes()))
    if sys.byteorder!='little':samples.byteswap()
    if len(samples)<20:raise ValueError('Die Dual-Sprachdatei enthält zu wenig Audio.')
    # One voice track: a modest lower pitch/pace and gentle high-frequency shelf.
    alpha=1-math.exp(-2*math.pi*2400/rate);previous=[0.0]*channels
    for i,value in enumerate(samples):
        ch=i%channels;previous[ch]+=alpha*(value-previous[ch])
        samples[i]=max(-32768,min(32767,round(.78*value+.22*previous[ch])))
    if sys.byteorder!='little':samples.byteswap()
    output=io.BytesIO()
    with wave.open(output,'wb') as target:
        target.setnchannels(channels);target.setsampwidth(2);target.setframerate(round(rate*.94));target.writeframes(samples.tobytes())
    return output.getvalue()


class DualVoice:
    def __init__(self,app):self.app=app
    def synthesize(self,*args,**kwargs):return colour(self.app.qwen_voice.synthesize(*args,**kwargs))
    def cancel(self,request_id):return self.app.qwen_voice.cancel(request_id)
