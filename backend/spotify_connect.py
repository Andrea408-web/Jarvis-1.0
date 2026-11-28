"""Spotify PKCE authorization and Web API. Account tokens stay in RAM only."""
import base64
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode, quote
from .providers import ProviderError, _NoRedirect

SCOPES='streaming user-read-email user-read-private user-read-playback-state user-modify-playback-state'
AUTH='https://accounts.spotify.com/authorize'
TOKEN='https://accounts.spotify.com/api/token'
API='https://api.spotify.com/v1'


def request_spotify(method,url,headers,body=None):
    if not (url==TOKEN or url.startswith(API+'/')):raise ValueError('Ungültiges Spotify-Ziel.')
    raw=None if body is None else (urlencode(body).encode() if url==TOKEN else json.dumps(body).encode())
    req=urllib.request.Request(url,data=raw,headers=headers,method=method)
    try:
        with urllib.request.build_opener(_NoRedirect()).open(req,timeout=15) as response:
            data=response.read(1_000_001)
        if len(data)>1_000_000:raise ValueError()
        value=json.loads(data) if data else {}
        if not isinstance(value,dict):raise ValueError()
        return value
    except urllib.error.HTTPError as error:
        status=error.code;error.close()
        messages={401:'Die Spotify-Anmeldung ist abgelaufen. Verbinde Spotify erneut.',403:'Spotify erlaubt diese Aktion nicht. Prüfe Premium, die App-Freigaben und die zugelassenen Testnutzer im Spotify-Dashboard.',429:'Spotify begrenzt gerade die Anfragen. Warte kurz; es gibt keinen automatischen Neuversuch.'}
        raise ProviderError(messages.get(status,'Spotify hat die Anfrage abgelehnt. Prüfe App-Einstellungen und Rückleitungs-Link.'),status if status in {401,403,429} else 502) from None
    except (OSError,ValueError,UnicodeError):
        raise ProviderError('Spotify ist nicht erreichbar oder hat keine gültige Antwort geliefert. Prüfe Verbindung und HTTPS-Zertifikate.',502) from None


def owner_key(value):
    if not isinstance(value,str) or not 1<=len(value)<=8192:raise ValueError('Ungültige Spotify-Sitzung.')
    return value


def image_url(value):
    from urllib.parse import urlsplit
    if not isinstance(value,str):return None
    try:
        p=urlsplit(value)
        host=(p.hostname or '').lower()
        return value if p.scheme=='https' and not p.username and not p.password and p.port in {None,443} and host.endswith(('.scdn.co','.spotifycdn.com')) else None
    except (TypeError,ValueError):return None


class SpotifyConnect:
    def __init__(self,transport=None,clock=None):
        self.transport=transport or request_spotify;self.clock=clock or time.monotonic
        self.lock=threading.RLock();self.pending={};self.sessions={};self.epochs={}

    def authorize(self,body,owner,redirect_uri):
        owner=owner_key(owner)
        if not isinstance(body,dict) or set(body)-{'client_id'}:raise ValueError('Bitte nur die öffentliche Spotify-Client-ID angeben.')
        client=body.get('client_id') or os.environ.get('JARVIS_SPOTIFY_CLIENT_ID','')
        if not isinstance(client,str) or not re.fullmatch(r'[A-Za-z0-9]{32}',client.strip()):raise ValueError('Es fehlt die öffentliche Client-ID deiner Spotify-App. Kein Client-Secret oder Passwort eingeben.')
        if not re.fullmatch(r'http://127\.0\.0\.1:[0-9]{1,5}/api/spotify/callback',redirect_uri):raise ValueError('Spotify hier bitte über den lokalen Mac-Server verbinden.')
        now=self.clock();state=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(64)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        with self.lock:
            self.pending={k:v for k,v in self.pending.items() if v['expires']>now and v['owner']!=owner}
            if len(self.pending)>=32:self.pending.pop(next(iter(self.pending)))
            self.epochs[owner]=self.epochs.get(owner,0)+1
            self.pending[state]={'epoch':self.epochs[owner],'owner':owner,'client':client.strip(),'verifier':verifier,'redirect':redirect_uri,'expires':now+600}
        return {'attempt':self.epochs[owner],'authorization_url':AUTH+'?'+urlencode({'client_id':client.strip(),'response_type':'code','redirect_uri':redirect_uri,'scope':SCOPES,'state':state,'code_challenge_method':'S256','code_challenge':challenge}), 'redirect_uri':redirect_uri}

    def callback(self,params):
        state=params.get('state','')
        with self.lock:pending=self.pending.pop(state,None)
        if not pending or pending['expires']<=self.clock():raise ValueError('Diese Spotify-Anmeldung ist abgelaufen oder gehört nicht zu einem gestarteten Verbindungsversuch. Starte sie in Jarvis erneut.')
        if params.get('error'):raise ValueError('Die Spotify-Freigabe wurde nicht erteilt. Du kannst sie in Jarvis erneut starten.')
        code=params.get('code')
        if not isinstance(code,str) or not 1<=len(code)<=4000:raise ValueError('Spotify hat keinen gültigen Anmeldecode geliefert.')
        token=self.transport('POST',TOKEN,{'Content-Type':'application/x-www-form-urlencoded'}, {'grant_type':'authorization_code','client_id':pending['client'],'code':code,'redirect_uri':pending['redirect'],'code_verifier':pending['verifier']})
        session=self._tokens(token,{'client':pending['client']})
        profile=self._api(session,'GET','/me')
        session['profile']=self._profile(profile)
        session['generation']=pending['epoch']
        with self.lock:
            if self.epochs.get(pending['owner'])!=pending['epoch']:raise ValueError('Der Verbindungsversuch wurde inzwischen beendet. Bitte erneut verbinden.')
            self.sessions[pending['owner']]=session
        return {'connected':True,'profile':dict(session['profile'])}

    def _tokens(self,raw,session):
        access=raw.get('access_token');refresh=raw.get('refresh_token') or session.get('refresh');expires=raw.get('expires_in',3600)
        if not isinstance(access,str) or not 1<=len(access)<=8192 or not isinstance(refresh,str) or not 1<=len(refresh)<=8192 or type(expires) is not int or not 30<=expires<=86400:raise ProviderError('Spotify hat keine gültige Sitzung geliefert.',502)
        return {**session,'access':access,'refresh':refresh,'expires':self.clock()+expires}

    def _profile(self,value):
        identifier=value.get('id')
        if not isinstance(identifier,str) or not 1<=len(identifier)<=200:raise ProviderError('Spotify hat kein gültiges Profil geliefert.',502)
        images=value.get('images',[]);photo=None
        if isinstance(images,list):
            for row in images[:3]:
                if isinstance(row,dict):photo=image_url(row.get('url'))
                if photo:break
        return {'id':identifier,'name':str(value.get('display_name') or identifier)[:100],'product':str(value.get('product') or 'unknown')[:30],'image':photo,'url':'https://open.spotify.com/user/'+quote(identifier,safe='')}

    def _session(self,owner):
        owner=owner_key(owner)
        with self.lock:
            session=self.sessions.get(owner)
            if not session:raise ProviderError('Bitte zuerst Spotify verbinden.',401)
            if session['expires']<=self.clock()+30:
                raw=self.transport('POST',TOKEN,{'Content-Type':'application/x-www-form-urlencoded'}, {'grant_type':'refresh_token','refresh_token':session['refresh'],'client_id':session['client']})
                session=self._tokens(raw,session);self.sessions[owner]=session
            return session

    def _api(self,session,method,path,body=None):
        return self.transport(method,API+path,{'Authorization':'Bearer '+session['access'],'Content-Type':'application/json'},body)

    def status(self,owner):
        owner=owner_key(owner)
        with self.lock:
            session=self.sessions.get(owner)
            return {'connected':bool(session),'connection_generation':session.get('generation',0) if session else 0,'client_id':session['client'] if session else '', 'configured':bool(os.environ.get('JARVIS_SPOTIFY_CLIENT_ID')),'profile':dict(session['profile']) if session else None,'session_only':True}

    def token(self,owner):
        session=self._session(owner)
        return {'access_token':session['access'],'expires_in':max(0,int(session['expires']-self.clock()))}

    def search(self,body,owner):
        if not isinstance(body,dict) or set(body)!={'query'} or not isinstance(body['query'],str) or not 1<=len(body['query'].strip())<=180:raise ValueError('Bitte Titel und gegebenenfalls Interpret mit höchstens 180 Zeichen angeben.')
        session=self._session(owner);query=body['query'].strip();parts=re.split(r'\s+(?:von|by)\s+',query,maxsplit=1,flags=re.I)
        if len(parts)==2 and all(part.strip() for part in parts):
            title,artist=[part.strip().replace(chr(34),'') for part in parts];query='track:'+chr(34)+title+chr(34)+' artist:'+chr(34)+artist+chr(34)
        data=self._api(session,'GET','/search?'+urlencode({'q':query,'type':'track','limit':8}))
        tracks=data.get('tracks',{});rows=tracks.get('items',[]) if isinstance(tracks,dict) else [];out=[]
        for track in rows[:8] if isinstance(rows,list) else []:
            if not isinstance(track,dict) or not re.fullmatch(r'[A-Za-z0-9]{22}',str(track.get('id',''))):continue
            artists=track.get('artists',[])
            out.append({'id':track['id'],'name':str(track.get('name') or 'Titel')[:200],'artists':', '.join(str(a.get('name',''))[:80] for a in artists[:6] if isinstance(a,dict)) if isinstance(artists,list) else '', 'uri':'spotify:track:'+track['id'],'url':'https://open.spotify.com/track/'+track['id']})
        return {'items':out}

    def play(self,body,owner):
        if not isinstance(body,dict) or set(body)!={'track_id','device_id'}:raise ValueError('Bitte Titel und Jarvis-Player angeben.')
        track=body['track_id'];device=body['device_id']
        if not isinstance(track,str) or not re.fullmatch(r'[A-Za-z0-9]{22}',track) or not isinstance(device,str) or not re.fullmatch(r'[A-Za-z0-9_-]{10,128}',device):raise ValueError('Ungültiger Spotify-Titel oder Player.')
        session=self._session(owner)
        if session['profile']['product']!='premium':raise ProviderError('Für vollständige Wiedergabe im Jarvis-Spotify-Player wird Spotify Premium benötigt.',403)
        self._api(session,'PUT','/me/player/play?'+urlencode({'device_id':device}),{'uris':['spotify:track:'+track]})
        return {'requested':True,'playing':False,'message':'Wiedergabe bei Spotify angefordert. Jarvis wartet auf den tatsächlichen Player-Status.'}

    def disconnect(self,owner):
        owner=owner_key(owner)
        with self.lock:
            self.epochs[owner]=self.epochs.get(owner,0)+1
            self.sessions.pop(owner,None)
            self.pending={k:v for k,v in self.pending.items() if v['owner']!=owner}
        return {'connected':False}
