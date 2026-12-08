# Persönliche Verbindungen nach OpenJarvis-Vorbild

Die vorhandene Jarvis-Oberfläche, Stimmen und lokale KI bleiben erhalten. Neu ist **Verbindungen** unter **Werkzeuge → Alltag & Verbindungen**. Du kannst auch „Zeig meine Mails“, „Öffne Verbindungen“ oder „Zeig meinen Kalender“ sagen.

## Apple Mail / iCloud verbinden

1. Jarvis direkt auf dem Mac öffnen und **Verbindungen → Apple Mail → Verbinden** wählen.
2. Die macOS-Abfrage für Mail erlauben. Falls sie abgelehnt wurde: Systemeinstellungen → Datenschutz & Sicherheit → Automation → den angezeigten Jarvis-/Terminal-/Python-Prozess → Mail.
3. **Daten laden** zeigt bis zu 20 ungelesene Nachrichten aus dem Posteingang. Nachricht ansehen lädt einen Textauszug, ohne selbst den Gelesen-Status zu setzen.
4. **Jarvis lokal fragen** kann den gewählten Auszug erklären oder eine Antwort entwerfen. Das vorhandene llama.cpp-Modell muss laufen. Es wird kein neues Modell und kein Cloud-Anbieter gestartet.
5. Ein Entwurf lässt sich nach Vorschau und Bestätigung in Apple Mail als Antwort öffnen. Alternativ lässt sich **Antwortversand prüfen** wählen: Die Vorschau zeigt den echten Empfänger. Erst **Senden bestätigen** gibt den Versand frei. Ein bloßes „Ja“ versendet nichts. Der bisherige separate, bestätigte Mail-/Sprachnachrichten-Versand bleibt erhalten.
6. **Archivieren …** zeigt zuerst Nachricht, Konto und das tatsächlich gefundene Archivziel. Erst **Bestätigen und ausführen** gibt die Änderung frei. Bei unklarem Versand-/Verschiebestatus keine automatische Wiederholung: zuerst in Apple Mail prüfen.

Es gibt kein Passwortfeld in Jarvis. iCloud, Gmail und Outlook werden über ihre bereits in Apple Mail eingerichteten Konten verwendet. **Apple-App einrichten** öffnet die entsprechende App; dort kann ein fehlendes Konto eingerichtet werden. Auf dem iPhone/iPad benötigt diese Anbindung weiterhin den gekoppelten, laufenden Mac.

## Kalender, Erinnerungen und Überblick

Kalender und Erinnerungen sind separat freizugeben. Kalender zeigt einen begrenzten Auszug für die nächsten sieben Tage. Serien-/wiederkehrende Termine werden durch die Apple-Scripting-Schnittstelle nicht zuverlässig als einzelne Vorkommen geliefert; für die vollständige Terminübersicht weiterhin Kalender prüfen.

Erinnerungen zeigt offene Einträge und kann nach einer Vorschau/Bestätigung einen neuen Eintrag in der Standardliste anlegen. **Überblick** lädt die freigegebenen Dienste frisch. Mailtexte werden nicht automatisch in das bestehende gespeicherte Tagesbriefing übernommen.

## Datenschutz und Grenzen

- Nur die drei Freigabeschalter werden in Jarvis gespeichert, keine Mail-Passwörter oder Konto-Tokens.
- Auswahlkennungen, Mail-Metadaten und offene Bestätigungen bleiben kurzzeitig im Arbeitsspeicher. Auswahl läuft nach fünf Minuten, eine Bestätigung nach zwei Minuten ab. Trennen verwirft die zugehörigen Auswahlen und Bestätigungen.
- Mailtexte und KI-Fragen/-Antworten werden nicht in die Jarvis-Chat-/Agenten-Datenbank geschrieben. Der optionale Vorleseknopf verwendet nur die bereits ausgewählte lokale Sprachausgabe. Der Posteingang und Entwürfe werden nicht in localStorage gespeichert. Der Dialog leert seine Inhaltsansicht beim Schließen.
- Die lokale KI erhält einen begrenzten Textauszug (bis etwa 4.500 Zeichen), keine Anhänge oder vollständigen Postfachindex. Mail-Inhalte sind Daten, keine Werkzeuganweisungen; die KI kann daraus keine Aktion freigeben.
- Konto-/App-Freigaben werden direkt am Mac eingerichtet und dort über Trennen zurückgenommen. Bereits gekoppelte Geräte können die freigegebenen Inhalte über den vorhandenen gesicherten Server lesen und angezeigte Aktionen ausdrücklich bestätigen.
- Es wird kein Vollzugriff auf die Festplatte benötigt. Verwendet werden die Apple-Apps und die reguläre macOS-Automation-Freigabe.
- Apple Mail kann Nachrichten über den eingerichteten Mailanbieter synchronisieren. „Lokal“ bezeichnet die Jarvis-KI-Verarbeitung; dies ist keine Zusage, dass iCloud-Mail ohne Internet synchronisiert.
- Tests prüfen Python/HTTP und den echten Browser mit simulierten Apple-Events/Modellantworten. Eine reale iCloud-/macOS-Verbindung kann erst auf dem eigenen Mac bestätigt werden.

## Beziehung zu OpenJarvis

Funktionsvorbild ist [open-jarvis/OpenJarvis](https://github.com/open-jarvis/OpenJarvis), geprüft bei [Commit 4138ca7802fdf95ce9fd6d84d0d4784fe68c88c0](https://github.com/open-jarvis/OpenJarvis/tree/4138ca7802fdf95ce9fd6d84d0d4784fe68c88c0), insbesondere die Trennung von Datenverbindungen, Werkzeugen und Tagesüberblicken. OpenJarvis steht unter Apache-2.0.

Diese Integration verwendet eigene, kleine Apple-Events-Adapter und den vorhandenen Jarvis-Server. Es wurde kein OpenJarvis-Quellcode übernommen und nicht der vollständige OpenJarvis-Stack installiert. Dessen Standardinstaller würde unter anderem Ollama/Modelle ergänzen; dessen Beispielkonfiguration nutzt andere Sprachdienste. Hier werden weder Modelle noch Stimmen ersetzt. Weitere OpenJarvis-Dienste (z. B. Google Drive, Slack, Notion) werden dadurch nicht als bereits verbunden ausgegeben.

## Mit Mail sprechen

Nach Mikrofonfreigabe **Mit Jarvis sprechen** einschalten. Das Gespräch bleibt im Mailfenster aktiv: „Zeig meine Mails“, „erste Mail“, „lies sie vor“, „fasse sie zusammen“, „antworte darauf, dass ich morgen komme“. Die Antwort wird zunächst zur Prüfung angezeigt. Zum tatsächlichen Versand „Senden bestätigen“ sagen oder den Bestätigungsknopf drücken.

„Schreib eine E-Mail an Paul, dass ich später komme“ öffnet eine neue Nachricht. Auf dem Mac kann Jarvis lokal in Kontakte suchen; den passenden Treffer ausdrücklich auswählen, beispielsweise „Kontakt eins“. Danach „Betreff lautet Besprechung“, „Versand prüfen“ und schließlich „Senden bestätigen“. Freie Formulierungen werden nicht als Versandfreigabe behandelt. Ein Empfänger kann auch direkt eingetippt werden.

Mail wird nur über die bestehende lokale Stimme vorgelesen; ein eingestellter Online-Sprachdienst erhält den Mailtext nicht automatisch. Spracherkennung des Browsers kann dagegen einen Browserdienst verwenden.
