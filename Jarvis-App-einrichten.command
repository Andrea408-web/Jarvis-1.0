#!/bin/bash
# Builds a local app bundle; no model, SDK or runtime downloads.
set -u
JARVIS_APP_ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
cd -- "$JARVIS_APP_ROOT" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo 'Python 3 fehlt. Verwende den Interpreter deiner vorhandenen Jarvis-Installation.'
  exit 1
fi
python3 -m backend.mac_app install
JARVIS_APP_STATUS=$?
if [ "$JARVIS_APP_STATUS" -eq 0 ]; then
  echo 'Fertig. Öffne Jarvis.app in deinem persönlichen Programme-Ordner. Ziehe sie bei Bedarf ins Dock.'
fi
read -r -p 'Zum Schließen Enter drücken.'
exit "$JARVIS_APP_STATUS"
