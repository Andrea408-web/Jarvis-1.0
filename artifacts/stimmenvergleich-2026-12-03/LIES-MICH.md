# Stimmenvergleich vom 3. Dezember 2026

Echte offline erzeugte Hörproben, keine produktseitige Stimmenumschaltung. Alle Kandidaten sprechen denselben Satz: „Sir, ich prüfe die Webseite und öffne die Einstellungen.“

1. Karlsson low: eigenständiger deutscher Sprecher.
2. Pavoque low: eigenständiger deutscher Sprecher.
3. Thorsten high: derselbe Sprecher wie Jarvis, anderes Modell.

Dual-Test: echte Thorsten-medium-Spur (Jarvis) plus Karlsson-Spur, nach zeitlicher Phonem-Anpassung mit Mischgewichten 0,8 und 0,2 bei zuvor gleicher RMS-Lautstärke. Kein neuronal verschmolzenes Modell und keine Garantie eines natürlichen Zwischenklangs. MP3-Vergleiche sind auf dieselbe Ziellautheit normalisiert; die WAV-Dateien enthalten die Synthese bzw. den unnormalisierten Mix.

Engine: sherpa-onnx 1.12.34, CPU, zwei Threads, jeweils nur ein geladenes Modell. Alle vier Archive wurden gegen die SHA256-Prüfsumme der offiziellen GitHub-Release-Dateiliste geprüft; siehe quellen.json. Modellgewichte sind nicht enthalten. Die Modellkarten von Hugging Face konnten wegen der Cloud-Netzwerksperre nicht gelesen werden; die jeweilige Originalquelle beschreibt die Nutzungsrechte; es wird keine Zusage kommerzieller Nutzungsrechte gemacht. Bei Karlsson/Pavoque meldete die Engine eine Phonemwarnung U+0327; bei Thorsten high/medium nicht. Aussprache und Klang müssen anhand der Proben beurteilt werden.

Quelle: https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models
