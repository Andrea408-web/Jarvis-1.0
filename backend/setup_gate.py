"""One-time local configuration lock. Device pairing is a separate boundary."""
import hashlib
import hmac
import json
import threading
import time
from pathlib import Path

CODE_DIGEST='0ebe2eca800cf7bd9d9d9f9f4aafbc0c77ae155f43bbbeca69cb256a24c7f9bb'


class SetupGate:
    def __init__(self, data_dir, clock=time.monotonic):
        self.path=Path(data_dir)/'setup-unlocked.json'
        self.clock=clock;self.lock=threading.RLock();self.failures=[]

    def status(self):
        try:unlocked=json.loads(self.path.read_text()).get('version')==1
        except (OSError,ValueError,AttributeError):unlocked=False
        return {'unlocked':unlocked,'scope':'local_configuration','device_pairing_required':True}

    def unlock(self, code):
        with self.lock:
            if self.status()['unlocked']:return self.status()
            now=self.clock();self.failures=[t for t in self.failures if now-t<60]
            if len(self.failures)>=5:raise ValueError('Zu viele Versuche. Bitte eine Minute warten.')
            if not isinstance(code,str) or len(code)>100 or not hmac.compare_digest(hashlib.sha256(code.encode()).hexdigest(),CODE_DIGEST):
                self.failures.append(now);raise ValueError('Der Einrichtungscode stimmt nicht. Bitte genau klein schreiben.')
            self.path.parent.mkdir(parents=True,exist_ok=True)
            temp=self.path.with_suffix('.tmp');temp.write_text('{"version":1}');temp.chmod(0o600);temp.replace(self.path)
            self.failures=[];return self.status()


def protects(method, path):
    if method=='GET' or path.endswith(('/stop','/cancel')):return False
    return (path in {'/api/settings','/api/proactive'} or path.startswith(('/api/credentials','/api/providers/','/api/mac-app/','/api/device-ai/prepare','/api/qwen-runtime/install','/api/qwen-voice/install','/api/natural-voice/install','/api/qwen-runtime/select','/api/mobile/start','/api/mobile/profile'))
            or path in {'/api/connections/connect','/api/connections/disconnect','/api/connections/setup'})
