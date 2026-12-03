# Karlsson und echter Dual-Mix

Erzeugt am 3. Dezember 2026 mit sherpa-onnx 1.12.34. Neue Hörproben: qwen-karlsson-klar.mp3/.wav und dual-jarvis-karlsson-klar.mp3/.wav. MP3s sind auf vergleichbare Lautheit normalisiert, WAVs sind die Ausgaben der Produktions-Nachbearbeitung. Kein neuronales Verschmelzen: Thorsten medium und Karlsson low werden getrennt synthetisiert und mit dem Standardbibliothek-Mixer aus backend/voice_mix.py im Verhältnis 80:20 nach Zeit- und Lautstärkeanpassung gemischt.

Karlsson: 67.100.500 Bytes im offiziellen Archiv, SHA256 5ba231af059746ac2052c9b7d7eaf116e07003dc6948066ab4f40951dca260af . Quelle: https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models . Originale Modellkarte: https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/karlsson/low/MODEL_CARD . Modellkarte war aus der Cloud nicht abrufbar; keine Zusage kommerzieller Nutzungsrechte. Keine Modellgewichte enthalten.

Thorsten: bestehendes Jarvis-Profil, unveränderte Modelldateien; Quelle https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models .

Nur die Sprachausgabe von Qwen und Dual ersetzt Sir durch Sör. Qwen verwendet length_scale 1.06, eine leichte Klangglättung und begrenzte Lautstärkeanhebung. Die Karlsson-Engine meldete im Test weiterhin eine einzelne unbekannte IPA-Combining-Phonemwarnung; eine allgemeine perfekte Aussprache ist damit nicht zugesichert. Aussprache und Klang bitte anhand der Proben beurteilen.
