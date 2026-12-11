"""Self-contained, hash-checked, rollback-capable patch installer embedded in .command."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import shlex
import tempfile
import uuid
import zipfile

PAYLOAD_B64='__PAYLOAD_B64__'
PAYLOAD_SHA='__PAYLOAD_SHA__'
ALLOWED={'backend/proactive.py','frontend/proactive.js','frontend/proactive.css','docs/PROAKTIVE-HINWEISE.md','backend/setup_gate.py','backend/mac_voice.js','frontend/setup-gate.js','frontend/phone-repair.css','frontend/workspace-shell.js','frontend/workspace-shell.css','frontend/mac-wake.js','backend/small_voice_setup.py','backend/voice_mix.py','backend/dual_voice.py','backend/browser_workspace.py','frontend/browser-workspace.js','frontend/browser-workspace.css','frontend/assistant-core.js','frontend/assistant-core.css','backend/assistant_tools.py','backend/daily_briefing.py','backend/dual_assistants.py','backend/local_documents.py','backend/model_setup.py','backend/qwen_runtime.py','backend/qwen_voice.py','frontend/dual-assistants.js','frontend/dual-assistants.css','frontend/local-tools.js','frontend/local-tools.css','frontend/assistant-setup.js','frontend/assistant-setup.css','frontend/wake-words.js','frontend/wake-words.css','docs/DUAL-LOCAL.md','docs/QWEN-RUNTIME.md','docs/NEUES-LOKALES-UPDATE.md','backend/qwen_mode.py','frontend/qwen-mode.js','frontend/qwen-mode.css','backend/web_routines.py','frontend/web-routines.js','frontend/web-routines.css','backend/public_cameras.py','frontend/public-cameras.js','frontend/public-cameras.css','frontend/public-cameras.json','backend/cameras.py','backend/mac_app.py','backend/mac_app_host.js','Jarvis-App-einrichten.command','docs/MAC-APP.md','frontend/mac-desktop.js','frontend/mac-desktop.css','backend/credentials.py','backend/voice.py','frontend/capabilities.js','frontend/capabilities.css','backend/company.py','frontend/company-view.js','backend/spotify_connect.py','frontend/spotify-connect.js','frontend/spotify-connect.css','frontend/spotify-callback.js','docs/SPOTIFY.md','backend/workbench.py','frontend/workbench-view.js','frontend/workbench-view.css','backend/request_language.py','frontend/focus-mode.js','frontend/focus-mode.css','frontend/aeris-holo.js','frontend/discord-helper.js','backend/system_check.py','docs/KERN-SYSTEM.md','backend/system_info.py','frontend/core-entry.js','frontend/core-entry.css','backend/media.py','frontend/media-player.js','frontend/media-player.css','docs/MUSIK-VIDEO.md','frontend/jarvis-hud.js','frontend/jarvis-hud.css','frontend/call-intro.js','frontend/conversation-room.js','frontend/conversation-room.css','frontend/app-menu.js','frontend/app-menu.css','frontend/style.css','docs/ANRUFE.md','backend/phone_calls.py','frontend/phone-calls.js','frontend/phone-calls.css','frontend/web-call.html','frontend/web-call.js','frontend/web-call.css'}|{'docs/TECHNIKLABOR-IRIS.md'}|{'backend/technik_lab.py','frontend/technik-lab.js','frontend/technik-lab-layout.js','frontend/technik-lab.css','frontend/technik-lab-icons.svg','frontend/iris.html','frontend/iris.js','frontend/iris.css','frontend/iris-core.js','frontend/iris-icon.svg'}|{'Jarvis-TV-starten.command', 'frontend/tv.css', 'docs/FERNSEHER.md', 'frontend/tv.html', 'frontend/pair.js', 'frontend/tv.js', 'USB-Jarvis/LIES-MICH.txt', 'USB-Jarvis/START-HIER.html'}|{'backend/hologram_project.py','backend/workshop_requirements.py','backend/workshop_jobs.py','backend/workshop_schema.py','backend/llamacpp.py','backend/workshop_feedback.py','backend/workshop_contours.py','backend/workshop_free.py','backend/workshop.py','frontend/workshop-conversation.js','frontend/workshop.js','frontend/workshop.css','frontend/personal-brain.js','frontend/vendor/brain/fsaverage5.bin','frontend/vendor/brain/LICENSE.txt','frontend/vendor/brain/NOTICE.txt','backend/personal_profile.py','frontend/personal-store.js','frontend/personal-memory.js','frontend/personal-memory.css','frontend/offline-ready.js','frontend/offline-ready.css','backend/roblox_plan.py','frontend/roblox-hero-client.lua','frontend/roblox-hero-server.lua','backend/inventions.py','frontend/invention-lab.js','frontend/invention-lab.css','frontend/layout-switch.js','frontend/layout-switch.css','backend/studio_bridge.py','frontend/roblox-plugin.lua','frontend/code-companion.js','backend/code_room.py','frontend/code-room.js','frontend/code-room.css','frontend/studio-tools.js','frontend/studio-tools.css','frontend/chess-pieces.js','frontend/play-chess.js','frontend/chess-ai.js','frontend/chess-worker.js','frontend/vendor/chess/chess.js','frontend/vendor/chess/LICENSE','frontend/vendor/chess/NOTICE.txt','frontend/play.js','frontend/play.css','backend/object_models.py','frontend/object-viewer.js','frontend/object-viewer.css','frontend/vendor/three/three.module.min.js','frontend/vendor/three/GLTFLoader.js','frontend/vendor/three/OrbitControls.js','frontend/vendor/three/BufferGeometryUtils.js','frontend/vendor/three/RoomEnvironment.js','frontend/vendor/three/LICENSE','frontend/vendor/three/NOTICE.txt','frontend/device-polish.css','frontend/quick-help.js','backend/audio_send.py','backend/confirmed_send.py','frontend/contacts-panel.html','frontend/contacts-panel.js','backend/apple_contacts.py','frontend/contact-request.js','frontend/device-business.js','frontend/hud-core.js','frontend/device-desk.js','backend/device_ai.py','backend/brands.py','frontend/device.html','frontend/device-app.js','frontend/device-ai.js','frontend/device-store.js','frontend/device-style.css','docs/IPAD-UNTERWEGS.md','backend/companion_tk.py','backend/video_style.py','frontend/video-renderer.js','frontend/quest-hands.js','frontend/quest-assistant.js','backend/video_metadata.py',
    'VR-Quest-verbinden.command','Jarvis-Helfer-starten.command','backend/easy_start.py','backend/video_editor.py','backend/video_native.js','frontend/video-editor.html','frontend/video-editor.js','frontend/companion-actions.js','backend/screen_view.py','backend/companion_window.py','backend/companion_window.js','frontend/jarvis-orb.js','frontend/companion.js','frontend/companion.css','backend/quest_window.py','frontend/headset-window.js','backend/quest_link.py','frontend/vr-guide.html','frontend/call.html','frontend/call-bridge.js','frontend/aeris-model.js','frontend/aeris-projects.js','backend/video_call.py','backend/native_vision.py','frontend/video-call.js','frontend/video-call.css','frontend/aeris-tracking.js','frontend/aeris-gestures.js','frontend/aeris-shell.css','frontend/aeris-shell.js','frontend/aeris-icon.svg','frontend/aeris-sw.js',
    'backend/arm_pose.py','frontend/aeris-pose.js',
    'frontend/aeris-xr.js',
    'frontend/aeris-assistant.js',
    'frontend/aeris.html','frontend/aeris.js',
    'backend/everyday.py','frontend/discover.js',
    'backend/task_router.py',
    'backend/input_access.py','backend/website.py','frontend/mobile.html','frontend/mobile-app.js','frontend/boot.js','frontend/task-board.js',
    'backend/web_assistant.py',
    'backend/mobile.py','frontend/pair.html','frontend/pair.js','frontend/manifest.webmanifest','frontend/app-icon.png',
    'backend/dialogue.py',
    'backend/notes.py',
    'frontend/office-3d.js',
    'frontend/lowpoly-stage.js',
    'backend/agents.py','frontend/office.js','backend/render_scene.py',
    'backend/models.py','backend/blender_scene.py','backend/persona.py','backend/local_ai.py','backend/ai.py','backend/openai_client.py',
    'README.md','docs/EINFACH-STARTEN.md','docs/PRUEFUNG.md',
    'backend/desktop.py','backend/astra_panel.js','frontend/astra.js','frontend/astra-panel.html','frontend/astra-panel.js','frontend/astra.css','frontend/world-news.js','docs/ASTRA.md',
    'backend/natural_voice.py','backend/server.py','backend/storage.py',
    'frontend/app.js','frontend/jarvis-voice.js','docs/NATUERLICHE-STIMME.md',
    'frontend/artifacts.js','backend/hub.py','frontend/mini-hub.js','frontend/index.html','frontend/extras.js','frontend/extras.css','frontend/conversation.js',
}

RETIRED={'frontend/astra-panel.js', 'frontend/companion.js', 'frontend/astra-panel.html', 'JARVIS-Astra-aktualisieren.command', 'backend/companion_window.js', 'docs/ASTRA.md', 'frontend/astra.css', 'frontend/companion.css', 'frontend/astra.js', 'frontend/companion-actions.js', 'updates/JARVIS-Astra-Update.zip', 'backend/astra_panel.js'}
ALLOWED=ALLOWED|RETIRED|{'frontend/desktop-control.js', 'frontend/assistant-companion-web.js', 'frontend/desktop-control.css', 'backend/assistant_companion.py', 'frontend/assistant-companion.js', 'frontend/assistant-companion.html', 'frontend/assistant-companion.css'}
ALLOWED=ALLOWED|{'frontend/connections.css', 'docs/OPENJARVIS-VERBINDUNGEN.md', 'backend/connections.py', 'frontend/connections.js', 'backend/apple_connections.js', 'frontend/connections.html'}

def payload_files(encoded=PAYLOAD_B64,checksum=PAYLOAD_SHA):
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>2000000 or hashlib.sha256(raw).hexdigest()!=checksum:raise ValueError('Der Nachrüsthelfer ist beschädigt. Es wurde nichts geändert.')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if set(archive.namelist())!=ALLOWED|{'manifest.json'}:raise ValueError('Unbekannte Dateien im Stimmenupdate.')
        if any(info.file_size>1000000 for info in archive.infolist()):raise ValueError('Das Stimmenupdate ist zu groß.')
        manifest=json.loads(archive.read('manifest.json'))
        files={name:archive.read(name) for name in ALLOWED}
    for name,data in files.items():
        if hashlib.sha256(data).hexdigest()!=manifest[name]['after']:raise ValueError('Das Stimmenupdate hat eine ungültige Prüfsumme.')
    return files,manifest


def compatible(root,files,manifest):
    root=Path(root)
    if not (root/'backend/server.py').is_file() or not (root/'frontend/app.js').is_file():return False
    for name in files:
        path=root/name
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):return False
        if path.exists():
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() not in ({manifest[name]['before'],manifest[name]['after']}|set(manifest[name].get('accepted_before',[]))):return False
        elif manifest[name]['before'] is not None and not manifest[name].get('remove'):return False
    return True


def choose_root(files,manifest):
    helper=Path(os.environ.get('JARVIS_VOICE_HELPER_DIR',str(Path.cwd())))
    if compatible(helper,files,manifest):return helper
    candidates=[]
    try:
        candidates=[path for path in helper.iterdir() if path.is_dir() and not path.is_symlink() and path.name.casefold().startswith('jarvis') and compatible(path,files,manifest)]
    except OSError:pass
    if len(candidates)==1:return candidates[0]
    try:
        result=subprocess.run(['/usr/bin/osascript','-e','POSIX path of (choose folder with prompt "Wähle deinen vorhandenen JARVIS-Ordner. Die Text-KI bleibt erhalten.")'],capture_output=True,text=True,timeout=180,check=True)
    except (OSError,subprocess.SubprocessError):raise ValueError('Ordnerauswahl abgebrochen. Es wurde nichts geändert.') from None
    root=Path(result.stdout.strip())
    if not compatible(root,files,manifest):raise ValueError('Dieser Ordner passt nicht zum geprüften Stimmenupdate oder Programmdateien wurden verändert. Es wurde nichts überschrieben. Unterstützt sind die bereitgestellten Versionen 232ba23, bd17dfd, 9bf0a4e und 539bd30; weder Jarvis noch die Text-KI werden automatisch neu geladen.')
    return root


def atomic_write(path,data,mode=0o644):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    descriptor,name=tempfile.mkstemp(prefix='.voice-update-',dir=path.parent)
    temporary=Path(name)
    try:
        with os.fdopen(descriptor,'wb') as output:output.write(data)
        temporary.chmod(mode);temporary.replace(path)
    finally:temporary.unlink(missing_ok=True)


def apply(root,files,manifest,install_callback):
    root=Path(root).resolve()
    if not compatible(root,files,manifest):raise ValueError('Eine Programmdatei wurde verändert. Das Update wird nicht darübergeschrieben.')
    private=root/'.jarvis'
    if private.is_symlink():raise ValueError('Der JARVIS-Einrichtungsordner darf nicht umgeleitet sein.')
    backup=private/'voice-update-backups'/uuid.uuid4().hex
    if not backup.resolve().is_relative_to(root):raise ValueError('Der Sicherungsordner darf den Projektordner nicht verlassen.')
    backup.mkdir(parents=True,mode=0o700)
    originals={};written=[]
    for name in files:
        target=root/name
        originals[name]=(target.read_bytes(),target.stat().st_mode&0o777) if target.exists() else None
        if originals[name]:
            destination=backup/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,destination)
    try:
        for name,data in files.items():
            target=root/name;written.append(name)
            if manifest[name].get('remove'):
                if name not in RETIRED or data:raise ValueError('Ungültige Dateientfernung im Update.')
                target.unlink(missing_ok=True)
            else:atomic_write(target,data,originals[name][1] if originals[name] else (0o755 if name.endswith('.command') else 0o644))
        install_callback(root)
    except BaseException:
        for name in reversed(written):
            previous=originals[name]
            if (root/name).is_file() and hashlib.sha256((root/name).read_bytes()).hexdigest() not in {manifest[name]['after'],manifest[name]['before']}:continue
            if previous:atomic_write(root/name,*previous)
            else:(root/name).unlink(missing_ok=True)
        raise
    return backup


def main():
    if platform.system()!='Darwin':raise ValueError('Dieser Nachrüsthelfer ist für den Mac. Es wurde nichts geändert.')
    if sys.version_info<(3,10):raise ValueError('Bitte denselben Python-3.10+-Interpreter wie für dein vorhandenes Jarvis verwenden.')
    files,manifest=payload_files();root=choose_root(files,manifest)
    print('Gefundenes Jarvis:',root,flush=True)
    print('Jarvis wird aktualisiert. Deine vorhandene Text-KI und persönlichen Daten bleiben erhalten. Die einfache Stimmen-Einrichtung bleibt unter 100 MB Download insgesamt.',flush=True)
    def install_voice(project):
        sys.path.insert(0,str(project));os.chdir(project)
        # The requested system-wide wake path needs the owned native app.
        # Building it uses macOS tools only; a failure never discards the web update.
        try:
            from backend.mac_app import install as install_app,status as app_status
            info=app_status(root=project)
            if not info['installed'] or info['update_required']:
                print('Jarvis.app wird lokal erstellt bzw. aktualisiert; keine Modelle werden geladen.',flush=True)
                install_app(root=project)
                print('Jarvis.app ist unter Programme im Benutzerordner bereit. Für eigenes Hey Jarvis nach Code-Freischaltung den Schalter unter Mac-App & Zugriff einschalten.',flush=True)
        except Exception as error:
            print('Die Web-App ist aktualisiert. Mac-App bitte über Mac-App & Zugriff erstellen: '+str(error),flush=True)
        if os.environ.get('JARVIS_SOURCE_ONLY')=='1' or os.environ.get('JARVIS_ASTRA_ONLY')=='1':return
        from backend.small_voice_setup import install
        from backend.storage import Store,default_data_dir
        voice=install(default_data_dir(),progress=lambda message:print(message,flush=True))
        if not voice.status()['installed']:raise ValueError('Die Sprachprobe war nicht erfolgreich. Die bisherige Einrichtung bleibt erhalten.')
        store=Store();store.update_settings({'voice_engine':'natural','voice_enabled':True,'elevenlabs_enabled':False})
    backup=apply(root,files,manifest,install_voice)
    print('\nFertig. Das JARVIS-Update ist eingerichtet. Bitte dein bisheriges JARVIS im Terminal mit Control+C beenden und normal mit 2-JARVIS-starten.command neu starten. Im Browser bei Bedarf Seite neu laden.',flush=True)
    print('Neustart-Befehl für genau diesen Jarvis-Ordner (erst das bisherige Jarvis mit Control+C beenden):',flush=True)
    print('cd -- '+shlex.quote(str(root))+' && python3 -m backend --easy-local',flush=True)
    print('Die Text-KI muss nicht neu eingerichtet werden. Sicherung der ersetzten Programmdateien:',backup,flush=True)


if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:print('\nAbgebrochen. Bereits ersetzte Programmdateien wurden zurückgesetzt.');sys.exit(1)
    except Exception as error:print('\nStimmen-Nachrüstung nicht abgeschlossen:',str(error));print('Die bisherigen Programmdateien wurden beibehalten oder wiederhergestellt.');sys.exit(1)
