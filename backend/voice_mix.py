"""Bounded, cancellable two-voice alignment using only Python's standard library.

Jarvis stays the leading waveform. A quieter second voice is aligned in time and
pitch-preserving stretched before mixing; this is not a neural speaker merger.
"""
import array
import cmath
import functools
import io
import math
import re
import sys
import wave

RATE=16000
SIZE=512
HOP=160
COARSE=3

def speech_text(text):
    # Applied only to speech; chat/history keep the original spelling.
    return re.sub(r'\bSir\b','Sör',text,flags=re.I)

def _check(event):
    if event is not None and event.is_set():raise ValueError('Sprachausgabe gestoppt.')

def decode(data):
    if len(data)>16000000:raise ValueError('Sprachdatei ist zu groß.')
    with wave.open(io.BytesIO(data),'rb')as w:
        channels=w.getnchannels();rate=w.getframerate()
        if w.getsampwidth()!=2 or channels not in {1,2} or not 8000<=rate<=96000:raise ValueError('Ungültige PCM-Sprachdatei.')
        values=array.array('h',w.readframes(w.getnframes()))
    if sys.byteorder!='little':values.byteswap()
    samples=[sum(values[i:i+channels])/(32768*channels) for i in range(0,len(values),channels)]
    if len(samples)<20:raise ValueError('Die Sprachdatei enthält zu wenig Audio.')
    return samples,rate

def encode(samples,rate=RATE):
    values=array.array('h',(max(-32768,min(32767,round(x*32767)))for x in samples))
    if sys.byteorder!='little':values.byteswap()
    out=io.BytesIO()
    with wave.open(out,'wb')as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(values.tobytes())
    return out.getvalue()

def soften(data):
    samples,rate=decode(data);previous=0.;alpha=1-math.exp(-2*math.pi*2600/rate)
    for i,x in enumerate(samples):
        previous+=alpha*(x-previous);samples[i]=.88*x+.12*previous
    # Quiet models get a bounded gain; no pitch change or artificial reverberation.
    rms=math.sqrt(sum(x*x for x in samples)/len(samples))
    peak=max(abs(x)for x in samples)
    if rms>1e-6:
        gain=min(3.,.085/rms,.94/max(peak,1e-9));samples=[x*gain for x in samples]
    return encode(samples,rate)

def _resample(samples,source):
    if source==RATE:return samples
    count=max(1,round(len(samples)*RATE/source));ratio=source/RATE;last=len(samples)-1;out=[]
    for i in range(count):
        p=min(last,i*ratio);q=int(p);fraction=p-q
        out.append(samples[q]*(1-fraction)+samples[min(q+1,last)]*fraction)
    return out

@functools.lru_cache(maxsize=12)
def _roots(size,inverse=False):return tuple(cmath.exp((2j if inverse else -2j)*math.pi*i/size)for i in range(size//2))

def _fft(values,inverse=False):
    a=list(values);n=len(a);j=0
    for i in range(1,n):
        bit=n>>1
        while j&bit:j^=bit;bit>>=1
        j^=bit
        if i<j:a[i],a[j]=a[j],a[i]
    size=2
    while size<=n:
        roots=_roots(size,inverse);half=size//2
        for start in range(0,n,size):
            for k,root in enumerate(roots):
                u=a[start+k];v=a[start+k+half]*root;a[start+k]=u+v;a[start+k+half]=u-v
        size*=2
    return [v/n for v in a]if inverse else a

WINDOW=tuple(.5-.5*math.cos(2*math.pi*i/SIZE)for i in range(SIZE))

def _spectrum(samples,event):
    padded=[0.]*(SIZE//2)+samples+[0.]*SIZE;result=[]
    for start in range(0,len(samples)+SIZE//2,HOP):
        _check(event);block=[padded[start+i]*WINDOW[i]for i in range(SIZE)]
        result.append(_fft(block)[:SIZE//2+1])
    return result

@functools.lru_cache(maxsize=1)
def _filters():
    mel=lambda f:2595*math.log10(1+f/700)
    bounds=[700*(10**((mel(80)+(mel(7000)-mel(80))*i/21)/2595)-1)for i in range(22)]
    filters=[]
    for a,b,c in zip(bounds,bounds[1:],bounds[2:]):
        filters.append([(k,max(0.,min((f-a)/(b-a),(c-f)/(c-b))))for k in range(SIZE//2+1)if a<=(f:=k*RATE/SIZE)<=c])
    return filters

def _features(spectra):
    rows=[]
    for spec in spectra[::COARSE]:
        energy=[math.log(max(1e-10,sum(abs(spec[k])**2*weight for k,weight in band)))for band in _filters()]
        rows.append([sum(value*math.cos(math.pi*(j+.5)*k/len(energy))for j,value in enumerate(energy))for k in range(1,9)])
    means=[sum(r[k]for r in rows)/len(rows)for k in range(8)]
    stds=[math.sqrt(sum((r[k]-means[k])**2 for r in rows)/len(rows))+1e-5 for k in range(8)]
    return [[(v-means[k])/stds[k]for k,v in enumerate(row)]for row in rows]

def _alignment(a,b,event):
    n,m=len(a),len(b);band=max(12,round(max(n,m)*.2));previous=[math.inf]*(m+1);previous[0]=0.;steps=[bytearray(m)for _ in range(n)]
    for i in range(1,n+1):
        _check(event);current=[math.inf]*(m+1);centre=i*m/n
        for j in range(max(1,int(centre-band)),min(m,int(centre+band))+1):
            options=(previous[j-1],previous[j]+.15,current[j-1]+.15);direction=min(range(3),key=options.__getitem__)
            current[j]=options[direction]+sum((x-y)**2 for x,y in zip(a[i-1],b[j-1]))/8;steps[i-1][j-1]=direction
        previous=current
    if not math.isfinite(previous[m]):raise ValueError('Die beiden Stimmen konnten nicht zeitlich angeglichen werden.')
    i,j=n-1,m-1;groups=[[]for _ in range(n)]
    while i>=0 and j>=0:
        groups[i].append(j);direction=steps[i][j]
        if direction==0:i-=1;j-=1
        elif direction==1:i-=1
        else:j-=1
    mapping=[]
    for group in groups:mapping.append(sum(group)/len(group)if group else mapping[-1]if mapping else 0.)
    smooth=[]
    for i in range(n):smooth.append(max(smooth[-1]if smooth else 0.,sum(mapping[max(0,i-1):i+2])/len(mapping[max(0,i-1):i+2])))
    return smooth

def mix(jarvis,qwen,event=None):
    x,rx=decode(jarvis);y,ry=decode(qwen);x=_resample(x,rx);y=_resample(y,ry)
    if max(len(x),len(y))>RATE*60:raise ValueError('Dual-Sprache bitte in kürzeren Abschnitten vorlesen.')
    sx=_spectrum(x,event);sy=_spectrum(y,event);mapping=_alignment(_features(sx),_features(sy),event)
    phase=[cmath.phase(v)for v in sy[0]];advance=[2*math.pi*HOP*k/SIZE for k in range(SIZE//2+1)]
    aligned=[0.]*(len(sx)*HOP+SIZE);weights=[0.]*len(aligned)
    for i in range(len(sx)):
        _check(event);p=min(len(mapping)-1,i/COARSE);q=int(p);fraction=p-q
        position=min(len(sy)-1.001,COARSE*(mapping[q]*(1-fraction)+mapping[min(q+1,len(mapping)-1)]*fraction));index=int(position);f=position-index
        positive=[]
        for k in range(SIZE//2+1):
            magnitude=abs(sy[index][k])*(1-f)+abs(sy[index+1][k])*f;positive.append(cmath.rect(magnitude,phase[k]))
            delta=cmath.phase(sy[index+1][k])-cmath.phase(sy[index][k])-advance[k];delta-=2*math.pi*round(delta/(2*math.pi));phase[k]+=advance[k]+delta
        full=positive+[v.conjugate()for v in positive[-2:0:-1]];block=_fft(full,True);start=i*HOP
        for k,w in enumerate(WINDOW):aligned[start+k]+=block[k].real*w;weights[start+k]+=w*w
    aligned=[v/max(weights[i],1e-8)for i,v in enumerate(aligned)];aligned=aligned[SIZE//2:SIZE//2+len(x)]
    rms=lambda s:math.sqrt(sum(v*v for v in s)/len(s))
    if rms(aligned)<1e-6 or rms(x)<1e-6:raise ValueError('Eine Stimme enthält kein ausreichendes Sprachsignal.')
    gain=rms(x)/rms(aligned);combined=[.8*a+.2*b*gain for a,b in zip(x,aligned)]
    peak=max(abs(v)for v in combined);scale=min(rms(x)/max(rms(combined),1e-8),.94/max(peak,1e-8))
    _check(event);return encode([v*scale for v in combined])
