# Jarvis meldet sich von selbst

1. Nach dem Update Jarvis vollständig beenden und neu starten; eine laufende Jarvis.app mit Cmd+Q beenden und neu öffnen.
2. Unter **Werkzeuge → Verbindungen** Apple Mail und/oder Kalender ausdrücklich verbinden, sofern noch nicht geschehen.
3. **Werkzeuge → Persönliche Hinweise** öffnen, den Modus und die gewünschten Quellen einschalten. Die Einrichtung wird einmal mit dem bereits vereinbarten Code freigeschaltet.
4. Vorlauf (5, 10, 15 oder 30 Minuten), Wichtigkeitswörter und Ruhezeiten wählen. Standard-Ruhezeit ist 22:00–08:00 nach der Uhr des Jarvis-Servers.
5. Einstellungen übernehmen und das Fenster schließen. Die Quellen werden ungefähr alle zwei Minuten geprüft. **Jetzt wirklich prüfen** prüft tatsächliche Daten, ist keine simulierte Nachricht. **Stimme ausprobieren** ist dagegen ausdrücklich nur eine Hörprobe.

Beispiel für einen tatsächlichen Termin: „Sir, entschuldige die Unterbrechung. Dein Termin beginnt in acht Minuten. Möchtest du den Kalender ansehen?“ Die Restzeit wird beim Abholen des Hinweises erneut berechnet; bereits begonnene Termine werden nicht nachträglich so angekündigt, als lägen sie noch vor dir.

## Browser oder Hintergrund-App

Ohne **Über Jarvis.app …** spricht die geöffnete, sichtbare normale Mac-Browseransicht. Mit diesem Schalter ist Jarvis.app der Empfänger und muss laufen. Der Hauptbrowser muss dann nicht geöffnet bleiben. Es wird nicht gleichzeitig an mehrere offene Fenster gesprochen.

Jarvis wartet, wenn gerade eine Aufgabe, Tonwiedergabe, ein Sprachgespräch oder ein Dialog aktiv ist. Nach einem gesprochenen Hinweis gilt eine Pause von mindestens fünf Minuten. Bei blockiertem Ton bleibt eine lesbare Karte mit **Anhören**; ein fehlgeschlagener Tonstart wird nicht als gesprochen bestätigt. Ein verlorener, abgelaufener Abspielauftrag wird verworfen, statt unkontrolliert doppelt vorgelesen zu werden. Es gibt keine Garantie für exakt einmalige Zustellung bei einem Prozessabsturz.

Mit der separaten Einstellung **Nach einem Hinweis … antworten können** und eingeschaltetem eigenem „Hey Jarvis“ darf die native Mac-Erkennung nach der abgeschlossenen Sprachausgabe bis zu 60 Sekunden zuhören. Das ist eine eigene ausdrückliche Auswahl; alle bisherigen Mikrofon-/Offline-Erkennungs-Voraussetzungen gelten. Ohne Antwort wartet Jarvis wieder auf das Aktivierungswort. „Ja“ zeigt echte Mail-/Kalenderdaten. „Warum ist das wichtig?“ erklärt den Auslöser. „Hinweise aus“ schaltet neue Hinweise aus. Dabei wird nichts automatisch versendet, beantwortet oder archiviert.

## Was tatsächlich geprüft wird

- Kalender: der bestehende begrenzte Apple-Kalender-Auszug (maximal 40 Einträge für die nächsten sieben Tage), Termine innerhalb des gewählten Vorlaufs. Wiederkehrende Termine werden durch die Apple-Scripting-Schnittstelle nicht zuverlässig als einzelne Vorkommen geliefert; die vollständige Terminübersicht weiterhin in Kalender prüfen.
- Mail: Metadaten von bis zu 20 ungelesenen Posteingangs-Mails. Bei der ersten erfolgreichen Prüfung nach Aktivierung bzw. Neustart entsteht ein Ausgangsstand. Nur anschließend neu beobachtete Nachrichten lösen bei einem passenden Wort im Betreff einen Hinweis aus. Die Wörter sind editierbar. Das ist eine transparente Wortregel, kein Beweis, dass eine Nachricht wirklich wichtig ist. Mailtexte und Anhänge werden dafür nicht gelesen; kein Sprachmodell bewertet private Mailinhalte.
- Allgemeine Mitteilungen von WhatsApp, Discord oder anderen Mac-Apps werden nicht ausgelesen. Es wird weder auf eine private Mitteilungs-Datenbank noch auf Bildschirmaufnahmen zugegriffen.

Standardmäßig werden weder Betreff noch Termintitel ausgesprochen. **Betreff und Termintitel mit aussprechen** ist eine zusätzliche Freigabe, da andere Menschen mithören könnten. Bei fehlenden Freigaben oder nicht erreichbaren Apple-Apps erscheint ein tatsächlicher Prüfungsfehler; es wird kein Hinweis erfunden.

## Speicherung und Grenzen

Nur die Einstellungen werden in einer lokalen Datei mit Benutzerzugriff gespeichert. Hinweistext, Ausgangsstand, Auswahlkennungen und Abspielaufträge bleiben im Arbeitsspeicher. Sie werden nicht in Chat, Jobs oder Browser-Speicher geschrieben und nicht an Cloud-KI geschickt. Die vorhandenen Verbindungsadapter halten Metadaten kurzzeitig im Arbeitsspeicher. Ein Server-Neustart verwirft vorgemerkte Hinweise; nach dem Neustart werden bereits vorhandene Mails wieder nur als Ausgangsstand angesehen.

Zum Anzeigen oder Vorlesen einer ausgewählten Mail gelten weiterhin die vorhandenen, ausdrücklich verwendeten Mailfunktionen. Eine Mail kann sich zwischen Hinweis und Öffnen geändert haben; Jarvis lädt den Posteingang frisch. Der Benutzer entscheidet, welche Nachricht geöffnet wird.

Ist Jarvis vollständig beendet, der Mac ausgeschaltet oder im Ruhezustand, laufen keine Prüfungen und kein Sprachdienst. Diese Web-App verspricht keine Hintergrund-Push-Mitteilungen bei geschlossener iPhone-/iPad-App. Gerätekopplung bleibt separat geschützt; Konfiguration und automatische Ausgabe dieses Modus sind direkt am Mac verfügbar.

Automatisierte Tests prüfen reale Python-/HTTP- und Browserabläufe, Baseline, Datenschutz, Ruhezeiten, fällige/abgelaufene Termine, mehrere Empfänger, blockierten Ton, Folgeantwort und Abschalten. Apple Events, Mikrofon und erzeugte Test-WAVs sind an den Systemgrenzen nachgebildet. Der tatsächliche native macOS-Speech-/Mail-/Kalenderlauf muss auf dem eigenen Mac geprüft werden.
