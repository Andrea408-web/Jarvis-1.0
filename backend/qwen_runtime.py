"""Explicit optional Qwen GGUF profile for one llama.cpp runtime on an 8-GB Mac.

Official metadata is resolved only on request. No model/network action occurs in
status(), resolve_selected_model() or ordinary startup. Large downloads require
an explicit approved=True installation call and a verified official LFS digest.
"""
from pathlib import Path
import hashlib
import json
import os
import platform
import re
import shutil
import tempfile
import threading

from . import easy_setup

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'qwen-3b'
REPOSITORY = 'Qwen/Qwen2.5-3B-Instruct-GGUF'
FILENAME = 'qwen2.5-3b-instruct-q4_k_m.gguf'
API = 'https://huggingface.co/api/models/' + REPOSITORY + '?blobs=true'
REPO_URL = 'https://huggingface.co/' + REPOSITORY
MAX_MODEL = 2_700_000_000
MIN_MODEL = 1_000_000_000
CONTEXT = 4096
_INSTALL_LOCK = threading.Lock()


def _sha(value):
    return isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value) is not None


def _private(root,create=False):
    root=Path(root).resolve();private=root/'.jarvis'
    if private.is_symlink():raise ValueError('Der lokale KI-Ordner darf nicht umgeleitet sein.')
    if create:private.mkdir(mode=0o700,parents=True,exist_ok=True)
    return private


def _read(root):
    path=_private(root)/'qwen-runtime.json'
    if not path.exists():return {'version':1,'selected_profile':'small','installed':None}
    if path.is_symlink():raise ValueError('Die Modellauswahl darf nicht umgeleitet sein.')
    try:value=json.loads(path.read_text())
    except (OSError,ValueError):raise ValueError('Die lokale Modellauswahl ist beschädigt. Bitte das kleine Modell erneut auswählen.')from None
    if not isinstance(value,dict) or set(value)!={'version','selected_profile','installed'} or value.get('version')!=1 or value.get('selected_profile')not in {'small',PROFILE}:raise ValueError('Ungültige lokale Modellauswahl.')
    if value['installed'] is not None:_installed(value['installed'],root)
    return value


def _installed(item,root):
    if not isinstance(item,dict) or set(item)!={'profile','repository','filename','revision','sha256','size'}:raise ValueError('Ungültige installierte Modellbeschreibung.')
    if item.get('profile')!=PROFILE or item.get('repository')!=REPOSITORY or item.get('filename')!=FILENAME or not _sha(item.get('sha256')) or not isinstance(item.get('revision'),str) or not re.fullmatch(r'[0-9a-f]{40}',item['revision']) or type(item.get('size'))is not int or not MIN_MODEL<=item['size']<=MAX_MODEL:raise ValueError('Das Modell entspricht keinem freigegebenen lokalen Profil.')
    folder=_private(root)/'qwen-models';path=folder/item['sha256']/FILENAME
    if folder.is_symlink() or path.parent.is_symlink() or path.is_symlink() or not path.resolve().is_relative_to(_private(root).resolve()):raise ValueError('Die Modelldatei darf nicht umgeleitet sein.')
    return path


def _write(root,value):
    folder=_private(root,True);target=folder/'qwen-runtime.json'
    if target.is_symlink():raise ValueError('Die Modellauswahl darf nicht umgeleitet sein.')
    descriptor,name=tempfile.mkstemp(prefix='.qwen-config-',dir=folder)
    try:
        with os.fdopen(descriptor,'w')as output:json.dump(value,output)
        Path(name).chmod(0o600);Path(name).replace(target)
    finally:Path(name).unlink(missing_ok=True)


def _verify(path,item,full=True):
    if not path.is_file() or path.stat().st_size!=item['size']:raise ValueError('Das optionale Qwen-Modell fehlt oder ist unvollständig. Kleines Modell auswählen oder das optionale Modell erneut einrichten.')
    with path.open('rb')as source:
        if source.read(4)!=b'GGUF':raise ValueError('Die lokale Modelldatei ist kein GGUF.')
    if full and easy_setup.digest(path)!=item['sha256']:raise ValueError('Die Prüfsumme des optionalen Qwen-Modells stimmt nicht. Es wurde nicht gestartet.')


def describe(profile=PROFILE,metadata_reader=None):
    """Resolve immutable official revision and SHA256; fetch only small metadata."""
    if profile!=PROFILE:raise ValueError('Nur das ausdrücklich vorgesehene Qwen-3B-Profil kann nachgerüstet werden.')
    reader=metadata_reader or easy_setup.metadata;value=reader(API)
    if not isinstance(value,dict) or value.get('id')!=REPOSITORY or not isinstance(value.get('sha'),str) or not re.fullmatch(r'[0-9a-f]{40}',value['sha']):raise ValueError('Die offizielle Quelle lieferte keine feste Qwen-Modellrevision. Kein Modelldownload gestartet.')
    if not isinstance(value.get('siblings'),list):raise ValueError('Die offizielle Dateiliste fehlt. Kein Modelldownload gestartet.')
    candidates=[x for x in value['siblings'] if isinstance(x,dict) and x.get('rfilename')==FILENAME]
    if len(candidates)!=1:raise ValueError('Das erwartete offizielle Qwen-3B-GGUF wurde nicht eindeutig angeboten. Kein Ersatzmodell wird geladen.')
    record=candidates[0];lfs=record.get('lfs') or {}
    if not isinstance(lfs,dict):raise ValueError('Die offizielle LFS-Prüfsumme fehlt.')
    values=[lfs[k].removeprefix('sha256:') if isinstance(lfs.get(k),str) else '' for k in ('sha256','oid') if k in lfs];size=lfs.get('size',record.get('size'));sha=values[0] if values else ''
    if not values or len(set(values))!=1 or type(size)is not int or not MIN_MODEL<=size<=MAX_MODEL or not _sha(sha):raise ValueError('Das optionale Qwen-Modell hat keine gültige offizielle SHA256-Prüfsumme oder passt nicht in das 8-GB-Profil.')
    return {'profile':PROFILE,'repository':REPOSITORY,'filename':FILENAME,'revision':value['sha'],'sha256':sha,'size':size,'download_url':REPO_URL+'/resolve/'+value['sha']+'/'+FILENAME,'source_url':REPO_URL,'context':CONTEXT,'parallel':1,'estimated_extra_disk_bytes':size+100_000_000}


def status(root=ROOT):
    """Local-only status; never hash gigabytes or access the Internet here."""
    try:
        value=_read(root);installed=False
        if value['installed']:
            path=_installed(value['installed'],root)
            try:_verify(path,value['installed'],full=False);installed=True
            except ValueError:pass
        return {'runtime':'llama.cpp','selected_profile':value['selected_profile'],'optional_installed':installed,'installed_size':value['installed']['size'] if value['installed'] else 0,'context':CONTEXT,'parallel':1,'max_threads':4,'automatic_download':False,'optional_profile':PROFILE,'source_url':REPO_URL,'message':'Ein lokaler Modellprozess, Antworten nacheinander. Das optionale 3B-Modell benötigt ungefähr 2 GB Download; die genaue offizielle Größe und Prüfsumme werden vor dem Download ermittelt. Es wird keine andere Architektur oder MLX/Ollama installiert.'}
    except ValueError as error:
        return {'runtime':'llama.cpp','selected_profile':'invalid','optional_installed':False,'automatic_download':False,'message':str(error)}


def select_profile(profile,root=ROOT):
    if _INSTALL_LOCK.locked():raise ValueError('Bitte die laufende Modelleinrichtung abschließen oder abbrechen, bevor du das Modell auswählst.')
    if profile not in {'small',PROFILE}:raise ValueError('Bitte kleines Modell oder Qwen-3B auswählen.')
    value=_read(root)
    if profile==PROFILE:
        if not value['installed']:raise ValueError('Qwen-3B ist noch nicht geprüft installiert. Es wird nichts automatisch heruntergeladen.')
        path=_installed(value['installed'],root);_verify(path,value['installed'])
    value['selected_profile']=profile;_write(root,value)
    return {**status(root),'restart_required':True,'message':'Modellauswahl gespeichert. Jarvis vollständig beenden und lokal neu starten; dadurch läuft nur ein Modellprozess. Es wurde kein zusätzlicher Prozess gestartet.'}


def install(profile=PROFILE,approved=False,root=ROOT,metadata_reader=None,fetcher=None,progress=None,cancel=None):
    """Download only after explicit approval, stage+verify, then select atomically.

    fetcher is the existing bounded native-curl downloader. A cancel Event is
    checked between metadata/download/verification phases; an active bounded
    curl transfer may finish before cancellation is observed.
    """
    if approved is not True:raise ValueError('Der zusätzliche Modelldownload muss ausdrücklich bestätigt werden.')
    if platform.system()!='Darwin':raise ValueError('Die optionale Modelleinstellung ist für deinen Mac. Hier wird nichts heruntergeladen.')
    if not _INSTALL_LOCK.acquire(blocking=False):raise ValueError('Eine optionale Modelleinrichtung läuft bereits.')
    def report(message):
        if cancel is not None and cancel.is_set():raise ValueError('Modelleinrichtung abgebrochen. Die bisherige Auswahl bleibt erhalten.')
        if progress:progress(message)
    try:
        report('Prüfe offizielle Modellrevision und SHA256 …');spec=describe(profile,metadata_reader);item={key:spec[key]for key in ['profile','repository','filename','revision','sha256','size']};value=_read(root);target=_installed(item,root)
        if target.is_file():
            _verify(target,item);value.update(installed=item,selected_profile=PROFILE);_write(root,value);return {**status(root),'restart_required':True,'message':'Bereits geprüftes Qwen-3B-Modell ausgewählt. Bitte Jarvis vollständig beenden und neu starten.'}
        folder=_private(root,True)/'qwen-models';folder.mkdir(mode=0o700,exist_ok=True)
        if shutil.disk_usage(folder).free<spec['size']+750_000_000:raise ValueError('Für das zusätzliche Qwen-Modell und die Prüfung fehlt freier Speicher. Die vorhandene kleine KI bleibt erhalten.')
        with tempfile.TemporaryDirectory(prefix='.qwen-download-',dir=folder)as temporary:
            path=Path(temporary)/FILENAME;report('Lade '+str(round(spec['size']/1_000_000))+' MB von der offiziellen Qwen-Quelle. Vorhandenes Modell bleibt erhalten.');(fetcher or easy_setup.fetch)(spec['download_url'],path,spec['size'])
            report('Prüfe Größe, GGUF-Kennung und vollständige SHA256 …');_verify(path,item);report('Modell geprüft. Speichere die lokale Auswahl …');target.parent.mkdir(mode=0o700,exist_ok=True);path.chmod(0o600);path.replace(target)
        value.update(installed=item,selected_profile=PROFILE);_write(root,value)
        return {**status(root),'restart_required':True,'message':'Qwen-3B wurde aus der offiziellen Quelle vollständig geprüft installiert. Bitte Jarvis vollständig beenden und neu starten; das kleine Modell bleibt erhalten.'}
    finally:_INSTALL_LOCK.release()


def resolve_selected_model(fallback_model,root=ROOT):
    value=_read(root)
    if value['selected_profile']=='small':return Path(fallback_model)
    if value['installed'] is None:raise ValueError('Die gewählte optionale KI ist noch nicht installiert. Kleines Modell erneut auswählen.')
    path=_installed(value['installed'],root);_verify(path,value['installed']);return path


def launch_args(executable,model,host='127.0.0.1',port=8081):
    if host!='127.0.0.1' or type(port)is not int or not 1<=port<=65535:raise ValueError('Der lokale Modellprozess muss auf Loopback laufen.')
    return [str(executable),'--model',str(model),'--host',host,'--port',str(port),'--ctx-size',str(CONTEXT),'--parallel','1','--threads',str(min(4,os.cpu_count()or 1)),'--batch-size','128','--ubatch-size','128']
