"""Repair/bootstrap both local voices with a hard aggregate download budget.

Existing working voices are reused. Fresh installs use official int8 exports of
the same Thorsten/Karlsson speakers; no language-model download or extra app.
"""
import json,os,platform,shutil,tempfile,uuid
from pathlib import Path
from . import natural_voice as nv
from .qwen_voice import QwenVoice,PROFILE,MODEL_CARD

LIMIT=98000000  # Leaves room for the small source updater within a 100 MB total.
def spec(profile,checksum):
    name='vits-piper-de_DE-'+profile+'-int8.tar.bz2'
    return {'name':name,'url':'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/'+name,'sha256':checksum,'maximum':29000000}
THORSTEN=spec('thorsten-medium','07e240b7b9c1fc9211d5a69512f8cbe11b3286c2ed79c15c076ac6ed427fdf13')
KARLSSON=spec('karlsson-low','04f57738da5d7929d46fb445c09697f8e3e2a4d6562708c6a2ac5fbec63bbfdb')

def plan(has_engine,has_qwen=False):
    selected=([]if has_qwen else[KARLSSON]) if has_engine else [nv.runtime_spec(platform.machine()),THORSTEN]+([]if has_qwen else[KARLSSON])
    if sum(s['maximum']for s in selected)>LIMIT:raise ValueError('Die Einrichtung überschreitet die Downloadgrenze. Es wurde nichts geladen.')
    return selected

def _activate(voice,engine,model_root,is_qwen):
    root=voice.root;root.mkdir(parents=True,exist_ok=True,mode=0o700)
    if root.is_symlink():raise ValueError('Der Sprachordner darf nicht umgeleitet sein.')
    stage=root/('build-'+uuid.uuid4().hex);stage.mkdir(mode=0o700);installed=None
    previous=(root/'installed.json').read_bytes()if(root/'installed.json').is_file()else None;activated=False
    try:
        target=stage/'engine/bin/sherpa-onnx-offline-tts';target.parent.mkdir(parents=True)
        shutil.copy2(engine/'bin/sherpa-onnx-offline-tts',target);shutil.copytree(engine/'lib',stage/'engine/lib',symlinks=False)
        shutil.copytree(model_root,stage/'voice',symlinks=False)
        models=list((stage/'voice').glob('*.onnx'))
        if len(models)!=1:raise ValueError('Das kompakte Sprachpaket ist unvollständig.')
        model=models[0];tokens=stage/'voice/tokens.txt';data=stage/'voice/espeak-ng-data'
        if not tokens.is_file()or not data.is_dir():raise ValueError('Die kompakten Sprachdaten sind unvollständig.')
        nv.check_macho(target,platform.machine());sample=stage/'test.wav'
        nv.generate(target,model,tokens,data,'Sör, die Stimme ist bereit.',sample,preset='system'if is_qwen else'jarvis');sample.unlink()
        installed=root/('voice-'+uuid.uuid4().hex);stage.rename(installed)
        moved=lambda p:installed/p.relative_to(stage)
        target,model,tokens,data=map(moved,[target,model,tokens,data])
        record={'version':1,'architecture':platform.machine(),'setup_profile':'compact-under-100mb','executable':str(target.relative_to(root)),'model':str(model.relative_to(root)),'tokens':str(tokens.relative_to(root)),'data_dir':str(data.relative_to(root)),'files':{str(p.relative_to(root)):nv.digest(p)for p in installed.rglob('*')if p.is_file()}}
        if is_qwen:record.update(voice_profile=PROFILE,model_card=MODEL_CARD)
        temp=root/'installed.tmp';temp.write_text(json.dumps(record));temp.chmod(0o600);temp.replace(root/'installed.json');activated=True;voice.verify()
        return voice
    except BaseException:
        if stage.exists():shutil.rmtree(stage)
        if activated:
            if previous is None:(root/'installed.json').unlink(missing_ok=True)
            else:(root/'installed.json').write_bytes(previous)
        if installed is not None:shutil.rmtree(installed,ignore_errors=True)
        raise

def _install(data_dir,progress):
    if platform.system()!='Darwin':raise ValueError('Die Stimmen bitte einmal direkt in Jarvis auf deinem Mac einrichten.')
    base=Path(data_dir);base.mkdir(parents=True,exist_ok=True)
    primary=nv.NaturalVoice(base)
    try:record=primary.verify();has_engine=True
    except (OSError,ValueError,TypeError,KeyError):record=None;has_engine=False
    secondary=QwenVoice(base);has_qwen=secondary.status()['installed']
    if has_engine and has_qwen:return secondary
    if shutil.disk_usage(base).free<500000000:raise ValueError('Zum Entpacken fehlt freier Speicher: Bitte etwa 500 MB Speicher freimachen. Der Download bleibt unter 100 MB.')
    selected=plan(has_engine,has_qwen);cache=base/'small-voice-downloads';archives={}
    if cache.is_symlink():raise ValueError('Der Downloadordner darf nicht umgeleitet sein.')
    for item in selected:
        progress('Sprachpakete werden geladen und geprüft. Download insgesamt unter 100 MB.')
        archives[item['name']]=nv.verified_download(item,cache)
    with tempfile.TemporaryDirectory(prefix='small-voice-',dir=base)as folder:
        folder=Path(folder)
        if not has_engine:
            progress('Die kleine Sprachengine und Thorsten werden geprüft.')
            runtime=nv.runtime_spec(platform.machine());engine=nv.extract_archive(archives[runtime['name']],folder/'runtime')
            model=nv.extract_archive(archives[THORSTEN['name']],folder/'thorsten');_activate(primary,engine,model,False)
        else:engine=primary._inside(record['executable']).parent.parent
        if has_qwen:result=secondary
        else:
            progress('Karlsson und der Dual-Modus werden eingerichtet.')
            model=nv.extract_archive(archives[KARLSSON['name']],folder/'karlsson')
            result=_activate(secondary,engine,model,True)
    for archive in archives.values():archive.unlink(missing_ok=True)
    return result

def install(data_dir,progress=lambda message:None):
    if platform.system()!='Darwin':raise ValueError('Die Stimmen bitte einmal direkt in Jarvis auf deinem Mac einrichten.')
    import fcntl
    root=QwenVoice(data_dir).root
    if root.is_symlink():raise ValueError('Der Sprachordner darf nicht umgeleitet sein.')
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(root/'install.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError('Die Stimmen werden bereits eingerichtet.')from None
        return _install(data_dir,progress)
    finally:os.close(fd)
