# Musik und Videos in Jarvis

## Radio oder einzelner Song

Sage „Mach mal Musik an“ oder tippe auf „Musik auswählen“. Die kleine Leiste bietet **Radio** und **Einzelner Song**. Nach der Auswahl kannst du den Sender oder Titel nennen oder in das Suchfeld schreiben. Im Sprachgespräch liest Jarvis den Suchstand vor; schriftliche Befehle bleiben schriftlich. Das Gespräch im Arbeitsmodus bleibt erhalten.

**Radio:** Beispielsweise „Spiel Gong 96.3“, „Wechsle auf Bayern 3“ oder einen Sender aus der Liste wählen. Jarvis sucht öffentliche HTTPS-Streams im Radio-Browser-Verzeichnis. Erst bestätigte Audiowiedergabe gilt als laufend. Blockiert der Browser den Start, einmal Abspielen antippen. Keine heimliche Ersatzmusik, keine erfundenen Streamadressen.

**Einzelner Song:** Beispielsweise „Spiel [Titel] von [Interpret]“. Jarvis sucht öffentlich auffindbare Spotify-Tracklinks. Ein eindeutig passender Treffer öffnet die offizielle Spotify-Karte, mehrere passende Treffer eine Auswahl. Songs werden nicht automatisch über YouTube gesucht. Jarvis verlangt weder eine Spotify-Verbindung noch eine Developer-App.

Findet Jarvis keinen Link, zeigt die Leiste „Auf Spotify suchen“ und eine Anleitung: Bei Spotify den Titel öffnen → Teilen → Songlink kopieren → in Jarvis einfügen. Ein direkter `https://open.spotify.com/track/…`-Link funktioniert auch ohne vorherige Suche. Album-, Playlist-, Episode- und Showlinks sind ebenfalls einbettbar. Die Trackkarte bleibt 152 Pixel hoch. Die Wiedergabe steuert man direkt in der offiziellen Karte; gegebenenfalls einmal Play antippen. Ob ganze Songs oder Vorschauen verfügbar sind und ob Anmeldung erforderlich ist, bestimmt Spotify. Premium allein garantiert keine vollständige Wiedergabe jeder Einbettung.

Suchbegriffe gehen an den öffentlichen Suchdienst; die offizielle Karte lädt Inhalte von Spotify. Jarvis führt dafür keine neue Wiedergabeliste, keine Kontoverbindung und keinen SDK-Player ein. Öffentliche Suche kann blockiert sein; dann bleibt die manuelle Linkeingabe verfügbar.

## Videos und eigene Dateien

Explizite Video-/YouTube-Befehle und gültige YouTube-Links verwenden weiterhin den offiziellen YouTube-Player. Bei privaten, gesperrten oder nicht einbettbaren Videos zeigt Jarvis den Anbieterfehler und einen direkten Link. Er umgeht keine Sperren. Ein normaler Songwunsch verwendet diesen Weg nicht.

Eigene Audio-/Videodateien lassen sich mehrfach auswählen oder hineinziehen. Die Warteschlange umfasst bis zu 32 lokale Dateien im Browser-Arbeitsspeicher; kein Upload. Der Browser muss den enthaltenen Codec unterstützen. Pause, Weiter, Stopp, Lautstärke und der große Player bleiben verfügbar. Schließen verwirft die lokale Auswahl; Browser- und Betriebssystemregeln können Hintergrundwiedergabe unterbrechen.

## Prüfung

Browserprüfungen verwenden echte lokale WAV-/Videodateien und kontrollierte Such-/Anbieterantworten. Geprüft werden Auswahl, Sprach-/Textbefehlswege, fehlende Treffer, Linkeinfügen, Kartengröße und Fehlerzustände. Echte Spotify-/YouTube-Verfügbarkeit und hörbare Anbieterwiedergabe wurden damit nicht belegt.
