# Echte lokale Hörproben

Qwen: Miro (`de_DE-miro-high`), synthetisiert lokal mit sherpa-onnx 1.12.34. Dual: dieselbe lokale Stimme, leicht tiefer/langsamer und mit sanfter Höhenabsenkung; keine zwei überlagerten Sprecher und kein verschmolzenes neuronales Modell. Jarvis/Thorsten wurden nicht verändert. Texte und Nachbearbeitung: dieses Projekt.

Modellquelle: https://huggingface.co/OpenVoiceOS/pipertts_de-DE_miro
Offizielles Archiv: https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models
Lizenz/Attribution: OpenVoiceOS / Jarbas; CC BY-NC-SA 4.0, https://creativecommons.org/licenses/by-nc-sa/4.0/ . Nur nicht kommerzielle Nutzung.

---
base_model:
- OpenVoiceOS/pipertts_nl-NL_miro
datasets:
- Jarbas/tts-train-synthetic-miro_de-DE
language:
- de
pipeline_tag: text-to-speech
---

See https://huggingface.co/OpenVoiceOS/pipertts_de-DE_miro
and https://github.com/OHF-Voice/piper1-gpl/discussions/27


# License


See also https://github.com/k2-fsa/sherpa-onnx/pull/2480


This model is licensed under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/).

- ✅ Always free for regular (non-commercial) users

- ❌ Commercial use is not allowed at this time

- 🔄 The author may relax the restrictions in the future (e.g., allow commercial use), but will not make them stricter


**Important:** You must include this license when redistributing the model or any derivatives.
