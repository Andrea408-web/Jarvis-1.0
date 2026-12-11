# Jarvis als lokale Mac-App

`Jarvis-App-einrichten.command` erstellt direkt auf deinem Mac eine kleine `Jarvis.app` unter `~/Applications` (dein persönlicher Programme-Ordner). Danach kannst du sie im Finder öffnen und ins Dock ziehen. Nach diesem Update eine bereits erstellte App einmal beenden und über **Mac-App & Zugriff → App erstellen / aktualisieren** erneuern, damit auch die kompilierte Fensterhülle auf dem neuen Stand ist. Alternativ im vorhandenen Jarvis-Ordner:

```bash
python3 -m backend.mac_app install
```

Die App verwendet den bisherigen Jarvis-Ordner und den Python-Interpreter, mit dem sie eingerichtet wurde. Sie enthält ein eigenes macOS-Fenster mit WebKit und öffnet keinen Hauptbrowser-Tab. Die bestehende lokale Engine, Modelle, Einstellungen und Bauprojekte werden weiterverwendet. Es werden weder Modelle noch ein SDK heruntergeladen. Das Paket wird mit den vorhandenen macOS-Werkzeugen kompiliert und lokal ad hoc signiert; es ist keine notarisiert verteilte Developer-ID-App. macOS-Sicherheitsregeln bleiben aktiv. Verschiebst du den Jarvis-Ordner oder entfernst Python, richte die App erneut ein.

## Starten und zurückholen

Ist auf `127.0.0.1:8765` bereits eine verifizierbare Jarvis-Sitzung erreichbar, verwendet die App sie weiter. Sonst startet sie die lokale Engine und gegebenenfalls das schon installierte llama.cpp-Modell. Ein fremder Dienst auf dem Port wird nicht beendet. Ist keine lokale KI ausgewählt oder fehlt die bisherige Installation, erscheint eine Fehlermeldung im App-Fenster.

Die App beginnt mit der vollständigen Jarvis-Oberfläche: Chat und vorhandene Werkzeuge bleiben im eigenen Mac-Fenster erreichbar. Über **Schwebender Kern** kannst du zusätzlich in die kompakte Ansicht wechseln; **Jarvis anzeigen · Esc** führt zurück. Der rote Fensterschließknopf schließt nur das sichtbare Fenster; die App bleibt als Applet geöffnet. Erneutes Öffnen beziehungsweise Aktivieren der App holt die vollständige Jarvis-Ansicht zurück. Die eigene Aktivierungswort-Erkennung lässt sich freiwillig unter Mac-App & Zugriff einschalten. Ohne diesen Schalter hört die App nicht im Hintergrund zu. Eine automatische Anmeldung wird nicht eingerichtet.

Beim vollständigen Beenden der App wird ihre selbst gestartete Engine beendet. Eine schon vorher laufende Terminal-Sitzung gehört weiterhin dir und wird nicht beendet. Der Quellordner bleibt erhalten. Bei einer erneuten Einrichtung wird eine bereits von dieser Installation erstellte App gesichert; eine fremde App gleichen Namens wird nicht überschrieben.

## Stimme, Mikrofon und Computersteuerung

Die App-Hülle ersetzt das Sprachmodell nicht und erweitert seine Fähigkeiten nicht automatisch. WebKit unterstützt Browser-Spracherkennung nicht überall wie Chrome/Safari. macOS-Diktat kann bei Bedarf Texte in das Eingabefeld schreiben. Mikrofon, Kamera, Bildschirmaufnahme, Bedienungshilfen und Apple-Events bleiben eigene macOS-Freigaben. Die App erteilt keine Berechtigungen automatisch und umgeht keine Sicherheitsmeldungen.

Die bestehenden geprüften Computeraktionen bleiben erhalten. Ein sichtbares App-Fenster ist kein Nachweis einer ausgeführten Mausaktion. Normale Telefon- oder WhatsApp-Anrufe werden durch diese App nicht zu KI-Telefonaten; deren Gesprächston steht dem WebKit-Fenster nicht automatisch zur Verfügung. Angeforderte externe Website-Links dürfen sich in deinem normalen Browser öffnen.

## Weißes oder nicht ladendes Fenster reparieren

Die App verwendet jetzt `http://localhost:8765` mit einer auf `localhost` begrenzten macOS-HTTP-Ausnahme. Die normale TLS-Prüfung für externe Dienste bleibt aktiv. Native Lade-/Fehlertexte und die Knöpfe **Erneut laden** und **Im Browser öffnen** sind von der Web-Oberfläche getrennt. WebKit-Fehler, ein beendeter Web-Inhaltsprozess und eine ausbleibende Antwort der Oberfläche erhalten eine sichtbare Meldung. Der Browser öffnet sich erst nach deinem Klick.

Nach dem Programmupdate die alte Jarvis.app mit **Cmd+Q** beenden. Im vorhandenen Jarvis-Ordner **Jarvis-App-einrichten.command** öffnen; dies baut die App-Hülle neu, ohne Modelle oder Stimmen zu laden. Danach die neue Jarvis.app starten. Nur die Python-/JavaScript-Dateien zu aktualisieren ändert die bereits kompilierte App-Hülle nicht. Alternativ im Jarvis-Ordner: `python3 -m backend.mac_app install`.

## Prüfstand

Automatisierte Tests prüfen App-Paketaufbau mit simuliertem macOS-Compiler, Besitzprüfung vor dem Überschreiben, sichere Loopback-Verbindung, Wiederverwendung einer bestehenden Engine und Prozessbereinigung. Der hier verfügbare Cloud-Rechner ist Linux. Ein echter macOS-Build, WebKit-Sprachfreigaben, Gatekeeper und native Fensteraktivierung müssen direkt am Mac geprüft werden. Der Installer meldet Fehler statt eine fehlende App als eingerichtet auszugeben.

## Eigenes „Hey Jarvis“ ohne Apple-Sprachsteuerung

1. Jarvis normal starten. Unter **Einrichtung** einmal den vereinbarten kleingeschriebenen Code eingeben.
2. **Werkzeuge → Mac-App & Zugriff → Hey Jarvis ohne Apple-Sprachsteuerung** einschalten. Eine fehlende oder veraltete eigene Mac-App wird lokal erstellt bzw. aktualisiert.
3. Jarvis.app öffnen und die macOS-Abfragen für Mikrofon und Spracherkennung erlauben. Die separate Apple-Sprachsteuerung bleibt ausgeschaltet.
4. „Hey Jarvis“ oder „Hey Qwen“ sagen, die Begrüßung abwarten, dann den Auftrag sprechen. Nach kurzer Sprechpause wird der Auftrag über die vorhandenen Werkzeuge bearbeitet. „Ruhemodus“ beendet das Gespräch und wartet wieder auf das Aktivierungswort.

Die eigene App muss geöffnet bleiben, darf aber hinter anderen Apps liegen. Vollständig beenden mit Cmd+Q beendet auch die native Erkennung. Der Schalter deaktiviert das Mikrofon wieder. Der Status im Einrichtungsfenster zeigt den tatsächlichen Zustand: aus, Freigabe erforderlich, Aktivierungswort, zuhören, pausiert oder Fehler. Während Jarvis spricht, eine Aktion läuft oder die Browser-Erkennung aktiv ist, pausiert die native Erkennung, damit sie sich nicht selbst beantwortet.

Verwendet werden AVAudioEngine und SFSpeechRecognizer mit `requiresOnDeviceRecognition=true`. Ist deutsche Offline-Erkennung auf dem Mac nicht verfügbar, wird sie nicht durch einen Online-Dienst ersetzt. Es werden keine Audioaufnahmen als Dateien, Stimmprofile oder Aktivierungswort-Transkripte gespeichert. Gesprochene fertige Aufträge werden wie normale Jarvis-Eingaben verarbeitet; der vorhandene Chatverlauf bleibt davon getrennt. Mailinhalte verwenden weiterhin den privaten Mailweg.

Dieser Weg lädt selbst kein Modell, keine zusätzliche App und kein SDK herunter. macOS muss die deutsche Offline-Spracherkennung bereits bereitstellen. Hardware, Sprachunterstützung und Systemfreigaben können das einschränken. Auf iPhone/iPad kann die Web-App unter iOS nicht dauerhaft bei geschlossenem Bildschirm oder außerhalb der App auf ein Aktivierungswort lauschen.

Der Cloud-Test führt den echten Erkennungscontroller gegen nachgebildete macOS-Schnittstellen aus (Freigaben, erzwungene Offline-Anfrage, Aktivierung, Folgeauftrag, Pause, Ruhemodus, Abschalten). Ein realer macOS-Mikrofon-/Speech-Test ist hier unter Linux nicht möglich.


## Selbstständige gesprochene Hinweise

Unter **Werkzeuge → Persönliche Hinweise** können bevorstehende Kalendertermine und neue ungelesene Mails Hinweise auslösen. Mail/Kalender müssen zuvor unter Verbindungen freigegeben sein. Der Hinweis-Modus ist standardmäßig aus und benötigt die einmalige Einrichtungscode-Freigabe.

Für Hinweise beim Arbeiten in anderen Apps **Über Jarvis.app …** auswählen und die aktuelle Jarvis.app geöffnet lassen. Ohne diese Auswahl spricht die normale Mac-Browseransicht, solange sie sichtbar ist. Es wird keine neue Stimme verwendet.

Mit **Nach einem Hinweis … antworten können** und eingeschaltetem eigenem „Hey Jarvis“ wartet die native Erkennung nach einem tatsächlich abgespielten Hinweis bis zu 60 Sekunden auf eine Antwort, auch im Hintergrund. „Ja“ öffnet den tatsächlichen Posteingang beziehungsweise Kalender. „Warum ist das wichtig?“ erklärt den konkreten Auslöser (Wortregel oder Terminvorlauf). Bei einer Antwort öffnet sich die Hauptansicht; danach gilt die normale Gesprächssteuerung. Ohne Antwort geht die Erkennung wieder zum Aktivierungswort zurück. Ohne Mikrofonfreigabe bzw. ohne unterstützte native Offline-Erkennung beginnt keine neue Aufnahme.

Weitere Details: [Persönliche Hinweise](PROAKTIVE-HINWEISE.md).
