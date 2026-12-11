"""Build a small local Mac app around the existing loopback Jarvis engine.

No signing bypass, startup service, model download or Internet connection is added.
The generated .app refers to this installation and its current Python interpreter.
"""
import argparse
import hashlib
import json
import os
import platform
import plistlib
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
URL='http://127.0.0.1:8765'
MARKER='jarvis-local-mac-app-v1'
_WRITE_LOCK=threading.RLock()


def paths(data_dir=None,create=True):
    from .storage import default_data_dir
    base=Path(data_dir) if data_dir else default_data_dir()
    folder=base/'mac-app'
    if create:folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    return {'ready':folder/'server-ready.json','state':folder/'window-state.json','visible':folder/'window-visible.txt','log':folder/'app.log','voice_prefs':folder/'native-voice-prefs.json','voice_status':folder/'native-voice-status.json'}


def _write(path,value):
    with _WRITE_LOCK:
        path=Path(path);temporary=path.with_suffix(path.suffix+'.tmp')
        temporary.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8');temporary.chmod(0o600);temporary.replace(path)


def status(data_dir=None,root=ROOT):
    app=Path.home()/'Applications/Jarvis.app';installed=False;installed_revision=None
    try:source_revision=hashlib.sha256(((Path(root)/'backend/mac_app_host.js').read_bytes()+(Path(root)/'backend/mac_voice.js').read_bytes())).hexdigest()
    except OSError:source_revision=None
    try:
        marker=json.loads((app/'Contents/Resources/jarvis-installation.json').read_text())
        installed=marker.get('marker')==MARKER and marker.get('root')==str(Path(root).resolve())
        if installed:installed_revision=marker.get('host_sha256')
    except (OSError,ValueError):pass
    info={'supported':platform.system()=='Darwin','installed':installed,'path':str(app),'running':False,'window_visible':False,'update_required':bool(installed and (not source_revision or installed_revision!=source_revision)),
          'message':'Lokale App-Hülle um deine bestehende Jarvis-Engine. macOS-Freigaben und ein leistungsfähiges Modell bleiben getrennte Voraussetzungen.'}
    files=paths(data_dir,create=False)
    if info['supported']:
        info['running']=running_server()
        try:info['window_visible']=files['visible'].is_file() and time.time()-files['visible'].stat().st_mtime<5
        except OSError:pass
    try:info['native_voice']=json.loads(files['voice_status'].read_text())
    except (OSError,ValueError):info['native_voice']={'enabled':False,'state':'off','message':'Native Spracherkennung ist aus.'}
    try:info['native_voice']['requested']=json.loads(files['voice_prefs'].read_text()).get('enabled') is True
    except (OSError,ValueError):info['native_voice']['requested']=False
    return info


def request_mode(mode='main',data_dir=None):
    if mode not in {'main','core','full'}:raise ValueError('Unbekannte App-Ansicht.')
    state={'mode':mode,'sequence':time.time_ns()};_write(paths(data_dir)['state'],state)
    return {'ok':True,'mode':mode,'message':'Fensteranzeige angefordert; kein Geräteauftrag ausgeführt.'}


def request_wake(data_dir=None):
    if platform.system()!='Darwin':raise ValueError('Das globale Aufwecken benötigt deinen Mac.')
    info=status(data_dir)
    if not info['installed']:raise ValueError('Erstelle zuerst Jarvis.app über Mac-App & Zugriff.')
    if info['update_required']:raise ValueError('Aktualisiere zuerst Jarvis.app, damit der neue Aufweckweg verfügbar ist.')
    _write(paths(data_dir)['state'],{'mode':'main','wake':True,'sequence':time.time_ns()})
    subprocess.run(['/usr/bin/open',info['path']],check=True,timeout=5)
    return {'ok':True,'message':'Aufwecken angefordert. Die App bestätigt die sichtbare Oberfläche; keine Aufnahme wurde im Hintergrund gestartet.'}


def set_native_voice(enabled,data_dir=None):
    if platform.system()!='Darwin':raise ValueError('Hey Jarvis außerhalb des Browsers benötigt die Mac-App. Auf iPhone/iPad kann iOS keine dauerhafte Hintergrundaufnahme für diese Web-App erlauben.')
    if not isinstance(enabled,bool):raise ValueError('Aktivierungswort ausdrücklich ein- oder ausschalten.')
    info=status(data_dir)
    if enabled and (not info['installed'] or info['update_required']):install(data_dir=data_dir);info=status(data_dir)
    _write(paths(data_dir)['voice_prefs'],{'enabled':enabled})
    if enabled:subprocess.run(['/usr/bin/open',info['path']],check=True,timeout=5)
    return {'enabled':enabled,'state':'requested','message':'Mikrofonstart angefordert. Erlaube die macOS-Abfragen in Jarvis.app; der Status zeigt anschließend den echten Erkennungszustand.' if enabled else 'Native Mikrofonaufnahme wird gestoppt.'}


def _json(path,token=''):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),_NoRedirect())
    request=urllib.request.Request(URL+path,headers={'X-Jarvis-Token':token})
    with opener.open(request,timeout=2) as response:
        raw=response.read(1_000_001)
    if len(raw)>1_000_000:raise ValueError('Unbekannter Dienst auf dem Jarvis-Port.')
    value=json.loads(raw)
    if not isinstance(value,dict):raise ValueError('Unbekannter Dienst auf dem Jarvis-Port.')
    return value


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):raise ValueError('Die App verbindet sich nur mit ihrem lokalen Jarvis-Port.')


def running_server():
    """A listening port alone is not proof of an existing Jarvis instance."""
    try:
        session=_json('/api/session');token=session.get('token')
        if not isinstance(token,str) or not token:raise ValueError('Unbekannter Dienst auf Port 8765.')
        status=_json('/api/status',token)
        if not isinstance(status.get('chat_revision'),str) or not isinstance(status.get('settings'),dict) or not isinstance(status.get('capabilities'),dict):raise ValueError('Unbekannter Dienst auf Port 8765.')
        return True
    except (OSError,ValueError,TypeError,KeyError):return False


def _occupied(port):
    with socket.socket() as sock:
        sock.settimeout(.3)
        return sock.connect_ex(('127.0.0.1',port))==0


def install(destination=None,root=ROOT,data_dir=None):
    if platform.system()!='Darwin':raise ValueError('Die lokale .app wird direkt auf deinem Mac erstellt. Hier wird keine fremde Architektur gebaut.')
    compiler=Path('/usr/bin/osacompile')
    if not compiler.is_file():raise ValueError('Das mit macOS gelieferte osacompile fehlt. Es wird nichts automatisch installiert.')
    root=Path(root).resolve();destination=Path(destination or Path.home()/'Applications/Jarvis.app').expanduser().resolve()
    if destination.suffix!='.app':raise ValueError('Bitte einen Zielnamen mit .app verwenden.')
    marker=destination/'Contents/Resources/jarvis-installation.json'
    if destination.exists():
        try:owned=json.loads(marker.read_text())
        except (OSError,ValueError):raise ValueError('Am Ziel liegt bereits eine andere App. Sie wird nicht überschrieben.') from None
        if owned.get('marker')!=MARKER or owned.get('root')!=str(root):raise ValueError('Eine andere Jarvis-Installation liegt am Ziel. Bitte einen anderen Namen wählen.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    files=paths(data_dir);files['log'].touch(mode=0o600,exist_ok=True)
    config={'marker':MARKER,'root':str(root),'python':str(Path(sys.executable).resolve()),'url':'http://localhost:8765/index.html?native_app=1',**{name:str(path) for name,path in files.items()}}
    if data_dir is not None:config['data_dir']=str(Path(data_dir).resolve())
    host_source=(root/'backend/mac_app_host.js').read_bytes()
    voice_source=(root/'backend/mac_voice.js').read_bytes()
    host_revision=hashlib.sha256(host_source+voice_source).hexdigest()
    source=host_source.decode('utf-8').replace('__JARVIS_CONFIG__',json.dumps(config,ensure_ascii=True)).replace('/*__JARVIS_NATIVE_VOICE__*/',voice_source.decode('utf-8'))
    with tempfile.TemporaryDirectory(prefix='.jarvis-app-',dir=destination.parent) as temp:
        temp=Path(temp);script=temp/'host.js';script.write_text(source,encoding='utf-8');built=temp/'Jarvis.app'
        result=subprocess.run([str(compiler),'-s','-l','JavaScript','-o',str(built),str(script)],capture_output=True,timeout=45)
        if result.returncode or not (built/'Contents/MacOS/applet').is_file():raise ValueError('macOS konnte die App nicht erstellen. Die bestehende Installation bleibt unverändert.')
        info=built/'Contents/Info.plist'
        try:
            with info.open('rb') as f:metadata=plistlib.load(f)
        except (OSError,ValueError,plistlib.InvalidFileException):raise ValueError('Das erstellte App-Paket ist unvollständig.') from None
        metadata.update(CFBundleName='Jarvis',CFBundleDisplayName='Jarvis',CFBundleIdentifier='local.jarvis.personal',NSMicrophoneUsageDescription='Jarvis verwendet das Mikrofon nur nach deiner Freigabe.',NSCameraUsageDescription='Jarvis sieht Kameraaufnahmen nur nach deiner Freigabe.',NSSpeechRecognitionUsageDescription='Jarvis erkennt nach deinem Einschalten Hey Jarvis und gesprochene Aufträge ausschließlich mit verfügbarer Offline-Erkennung.',NSAppleEventsUsageDescription='Explizit bestätigte Jarvis-Aufträge können andere lokale Apps bedienen.',NSHighResolutionCapable=True)
        metadata['NSAppTransportSecurity']={'NSAllowsLocalNetworking':True,'NSExceptionDomains':{'localhost':{'NSExceptionAllowsInsecureHTTPLoads':True,'NSIncludesSubdomains':False}}}
        with info.open('wb') as f:plistlib.dump(metadata,f)
        resource=built/'Contents/Resources/jarvis-installation.json';resource.parent.mkdir(parents=True,exist_ok=True);resource.write_text(json.dumps({'marker':MARKER,'root':str(root),'host_sha256':host_revision}));resource.chmod(0o600)
        # Info.plist/resource edits invalidate an existing applet seal. Re-seal
        # locally, without a Developer-ID, notarization or trust-policy changes.
        signer=Path('/usr/bin/codesign')
        if not signer.is_file():raise ValueError('Das macOS-Werkzeug codesign fehlt. Die App wurde nicht als eingerichtet gemeldet.')
        signed=subprocess.run([str(signer),'--force','--sign','-',str(built)],capture_output=True,timeout=30)
        if signed.returncode:raise ValueError('macOS konnte die App nicht lokal signieren. Die bestehende App bleibt unverändert.')
        backup=destination.with_name(destination.name+'.previous-'+str(time.time_ns()))
        if destination.exists():destination.rename(backup)
        try:shutil.move(str(built),str(destination))
        except OSError:
            if backup.exists() and not destination.exists():backup.rename(destination)
            raise
    return {'path':str(destination),'message':'Jarvis.app erstellt. Sie verwendet deinen vorhandenen Jarvis-Ordner und Python; keine Modelle nachgeladen.'}


def serve(ready_file,parent_pid=None,data_dir=None):
    if platform.system()!='Darwin':raise ValueError('Der App-Start ist für macOS vorgesehen.')
    ready_file=Path(ready_file);ready_file.unlink(missing_ok=True);child=None;done=threading.Event()
    if running_server():
        _write(ready_file,{'ready':True,'reused':True,'url':URL+'/index.html?native_app=1'});return
    if _occupied(8765):raise ValueError('Port 8765 ist bereits durch einen anderen Dienst belegt. Es wird kein Prozess beendet.')
    from .storage import Store
    settings=Store(data_dir).settings()
    provider=settings.get('ai_provider')
    if provider not in {'llamacpp','ollama'}:raise ValueError('Wähle in Jarvis zuerst deine vorhandene lokale KI und starte die App danach erneut. Die App richtet keine neue KI automatisch ein.')
    try:
        if provider=='llamacpp' and not _occupied(8081):
            from .easy_setup import preflight,read_installation
            executable,model=read_installation(preflight(check_space=False))
            environment=dict(os.environ)
            for name in ['OPENAI_API_KEY','GEMINI_API_KEY','ELEVENLABS_API_KEY']:environment.pop(name,None)
            from .qwen_runtime import resolve_selected_model,launch_args
            model=resolve_selected_model(model)
            child=subprocess.Popen(launch_args(executable,model),env=environment)
        def monitor():
            announced=False
            while not done.wait(.35):
                if parent_pid and os.getppid()!=parent_pid:
                    os.kill(os.getpid(),signal.SIGINT);return
                if not announced and running_server():
                    _write(ready_file,{'ready':True,'reused':False,'url':URL+'/index.html?native_app=1'});announced=True
        threading.Thread(target=monitor,daemon=True,name='jarvis-app-watch').start()
        from .server import main
        main(['--host','127.0.0.1','--port','8765',*(['--data-dir',str(data_dir)] if data_dir else [])])
    finally:
        done.set()
        if child is not None and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=5)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)


def main(argv=None):
    parser=argparse.ArgumentParser(description='Lokale Jarvis-Mac-App erstellen/starten, ohne Downloads.')
    sub=parser.add_subparsers(dest='command',required=True)
    build=sub.add_parser('install');build.add_argument('--destination');build.add_argument('--data-dir')
    service=sub.add_parser('serve');service.add_argument('--ready-file',required=True);service.add_argument('--parent-pid',type=int);service.add_argument('--data-dir')
    wake=sub.add_parser('focus');wake.add_argument('--mode',choices=['main','core','full'],default='main');wake.add_argument('--data-dir')
    args=parser.parse_args(argv)
    if args.command=='install':print(install(args.destination,data_dir=args.data_dir)['path'])
    elif args.command=='serve':serve(args.ready_file,args.parent_pid,args.data_dir)
    else:print(json.dumps(request_mode(args.mode,args.data_dir)))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError) as error:print(str(error),file=sys.stderr);sys.exit(1)
