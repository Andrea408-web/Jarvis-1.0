# Jarvis als lokale Mac-App

`Jarvis-App-einrichten.command` erstellt direkt auf deinem Mac eine kleine `Jarvis.app` unter `~/Applications` (dein persönlicher Programme-Ordner). Danach kannst du sie im Finder öffnen und ins Dock ziehen. Nach diesem Update eine bereits erstellte App einmal beenden und über **Mac-App & Zugriff → App erstellen / aktualisieren** erneuern, damit auch die kompilierte Fensterhülle auf dem neuen Stand ist. Alternativ im vorhandenen Jarvis-Ordner:

```bash
python3 -m backend.mac_app install
```

Die App verwendet den bisherigen Jarvis-Ordner und den Python-Interpreter, mit dem sie eingerichtet wurde. Sie enthält ein eigenes macOS-Fenster mit WebKit und öffnet keinen Hauptbrowser-Tab. Die bestehende lokale Engine, Modelle, Einstellungen und Bauprojekte werden weiterverwendet. Es werden weder Modelle noch ein SDK heruntergeladen. Das Paket wird mit den vorhandenen macOS-Werkzeugen kompiliert und lokal ad hoc signiert; es ist keine notarisiert verteilte Developer-ID-App. macOS-Sicherheitsregeln bleiben aktiv. Verschiebst du den Jarvis-Ordner oder entfernst Python, richte die App erneut ein.

## Starten und zurückholen

Ist auf `127.0.0.1:8765` bereits eine verifizierbare Jarvis-Sitzung erreichbar, verwendet die App sie weiter. Sonst startet sie die lokale Engine und gegebenenfalls das schon installierte llama.cpp-Modell. Ein fremder Dienst auf dem Port wird nicht beendet. Ist keine lokale KI ausgewählt oder fehlt die bisherige Installation, erscheint eine Fehlermeldung im App-Fenster.

Die App beginnt mit der vollständigen Jarvis-Oberfläche: Chat und vorhandene Werkzeuge bleiben im eigenen Mac-Fenster erreichbar. Über **Schwebender Kern** kannst du zusätzlich in die kompakte Ansicht wechseln; **Jarvis anzeigen · Esc** führt zurück. Der rote Fensterschließknopf schließt nur das sichtbare Fenster; die App bleibt als Applet geöffnet. Erneutes Öffnen beziehungsweise Aktivieren der App holt die vollständige Jarvis-Ansicht zurück. macOS-Sprachsteuerung kann als gesonderte, freiwillige Systemeinstellung einen eigenen Befehl zum Öffnen der App ausführen. Die App richtet keine ständig laufende Mikrofonüberwachung oder automatische Anmeldung ein.

Beim vollständigen Beenden der App wird ihre selbst gestartete Engine beendet. Eine schon vorher laufende Terminal-Sitzung gehört weiterhin dir und wird nicht beendet. Der Quellordner bleibt erhalten. Bei einer erneuten Einrichtung wird eine bereits von dieser Installation erstellte App gesichert; eine fremde App gleichen Namens wird nicht überschrieben.

## Stimme, Mikrofon und Computersteuerung

Die App-Hülle ersetzt das Sprachmodell nicht und erweitert seine Fähigkeiten nicht automatisch. WebKit unterstützt Browser-Spracherkennung nicht überall wie Chrome/Safari. macOS-Diktat kann bei Bedarf Texte in das Eingabefeld schreiben. Mikrofon, Kamera, Bildschirmaufnahme, Bedienungshilfen und Apple-Events bleiben eigene macOS-Freigaben. Die App erteilt keine Berechtigungen automatisch und umgeht keine Sicherheitsmeldungen.

Die bestehenden geprüften Computeraktionen bleiben erhalten. Ein sichtbares App-Fenster ist kein Nachweis einer ausgeführten Mausaktion. Normale Telefon- oder WhatsApp-Anrufe werden durch diese App nicht zu KI-Telefonaten; deren Gesprächston steht dem WebKit-Fenster nicht automatisch zur Verfügung. Angeforderte externe Website-Links dürfen sich in deinem normalen Browser öffnen.

## Weißes oder nicht ladendes Fenster reparieren

Die App verwendet jetzt `http://localhost:8765` mit einer auf `localhost` begrenzten macOS-HTTP-Ausnahme. Die normale TLS-Prüfung für externe Dienste bleibt aktiv. Native Lade-/Fehlertexte und die Knöpfe **Erneut laden** und **Im Browser öffnen** sind von der Web-Oberfläche getrennt. WebKit-Fehler, ein beendeter Web-Inhaltsprozess und eine ausbleibende Antwort der Oberfläche erhalten eine sichtbare Meldung. Der Browser öffnet sich erst nach deinem Klick.

Nach dem Programmupdate die alte Jarvis.app mit **Cmd+Q** beenden. Im vorhandenen Jarvis-Ordner **Jarvis-App-einrichten.command** öffnen; dies baut die App-Hülle neu, ohne Modelle oder Stimmen zu laden. Danach die neue Jarvis.app starten. Nur die Python-/JavaScript-Dateien zu aktualisieren ändert die bereits kompilierte App-Hülle nicht. Alternativ im Jarvis-Ordner: `python3 -m backend.mac_app install`.

## Prüfstand

Automatisierte Tests prüfen App-Paketaufbau mit simuliertem macOS-Compiler, Besitzprüfung vor dem Überschreiben, sichere Loopback-Verbindung, Wiederverwendung einer bestehenden Engine und Prozessbereinigung. Der hier verfügbare Cloud-Rechner ist Linux. Ein echter macOS-Build, WebKit-Sprachfreigaben, Gatekeeper und native Fensteraktivierung müssen direkt am Mac geprüft werden. Der Installer meldet Fehler statt eine fehlende App als eingerichtet auszugeben.

## „Hey Jarvis“ außerhalb des Browsers

Der Programm-Updater erstellt oder aktualisiert die eigene Mac-App, wenn die macOS-Werkzeuge verfügbar sind. Sonst **Werkzeuge → Mac-App & Zugriff → App erstellen / aktualisieren** wählen. Dann die App vollständig beenden und neu öffnen.

Einmalig in **Systemeinstellungen → Bedienungshilfen → Sprachsteuerung** die Sprachsteuerung aktivieren. macOS kann dafür Sprachdateien laden. Unter **Befehle → +** einen eigenen Befehl einrichten:

- Ausdruck: **Hey Jarvis**
- Verwendung: **Beliebige App**
- Aktion: **Finder-Objekte öffnen** beziehungsweise **App öffnen**, dann `~/Applications/Jarvis.app` auswählen.

Damit übernimmt macOS das globale Aktivierungswort. Beim Öffnen oder Zurückholen begrüßt Jarvis dich mit der vorhandenen Stimme und aktiviert das Gespräch, soweit die WebKit-Spracherkennung verfügbar ist. Andernfalls liegt der Fokus im Eingabefeld: über macOS-Sprachsteuerung diktieren und „Drücke Eingabetaste“ sagen. **Aufwecken testen** prüft das Öffnen, richtet aber keinen Systembefehl ein. Der Browser muss dafür nicht geöffnet bleiben; macOS-Sprachsteuerung muss aktiv sein. Die App installiert keinen eigenen versteckten Mikrofon-Dienst.
