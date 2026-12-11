# Lokaler Modus, Website-Routinen und Kamerakarte

## Was tatsächlich neu ist

- **Zu Qwen wechseln** beziehungsweise „Wechsle zu Qwen“ aktiviert die vorhandene lokale Qwen-Engine; es wird kein Modell heruntergeladen und keine stärkere KI behauptet. Violetter Roboterkern, kurze rote Verbindungsanimation, auch im Arbeitsmodus. Die Animation beendet keine Prozesse. Bestehende Werkzeugrechte bleiben erhalten. Die Text-KI arbeitet lokal; eine freiwillig ausgewählte Online-Stimme ist ein separater Dienst.
- **Website-Routinen** prüft öffentliche HTTPS-Seiten nach ausdrücklicher Bestätigung auf Erreichbarkeit oder Textänderungen. Beispiel: „Prüfe https://example.com alle 30 Minuten“. Verlauf, Pause, manuelle Prüfung und Löschen stehen im Fenster bereit. Die Uhr läuft auf dem Jarvis-Server und nur solange dieser läuft. Kein iOS-Hintergrundserver, kein angemeldetes Bot-Hosting-Klicken. Verlängerungswünsche bereiten eine Erinnerung vor; eine erfolgreiche Bot-Verlängerung wird nicht behauptet. Gespeichert werden Link, Zeitplan, Texthash und ein begrenzter Ergebnisverlauf, keine Website-Zugangsdaten.
- **Kamerakarte** oder „Zeige öffentliche Kameras in Deutschland“ öffnet den Globus. Sieben kuratierte Betreiberstandorte, darunter drei in Deutschland. Nach Auswahl wird eine Betreiberseite innerhalb von Jarvis angefordert. Manche Anbieter verbieten Einbettungen oder verlangen Interaktion. Ein geladener Rahmen ist kein Nachweis eines laufenden Livebildes. Der Katalog ist offline verfügbar; Kamerabilder brauchen Internet. Keine Suche nach privaten oder ungeschützten Kameras.
- **Mac-App** erkennt eine veraltete kompilierte App-Hülle und zeigt an, dass sie einmal neu erstellt werden muss. WebKit darf hinter der nativen Ladeanzeige arbeiten, statt auf eine unsichtbare Webseite zu warten. Eine ausbleibende Engine-Antwort bekommt nach 90 Sekunden eine sichtbare Meldung.
- **Websiteentwürfe** haben stärker unterscheidbare Produkt-, Portfolio- und Unternehmenslayouts. Es bleiben lokale HTML-Entwürfe, keine automatisch angebundenen Shops oder Buchungssysteme.

## Mac-App einmal erneuern

Die bisherige App mit Cmd+Q beenden. Nach Installation des gemeinsamen Updates im Jarvis-Ordner **Jarvis-App-einrichten.command** öffnen. Das erstellt die App-Hülle neu, ohne KI oder Stimme nachzuladen. Native macOS-Ausführung muss am Gerät geprüft werden; die Cloud prüft Verträge und simulierte WebKit-Fehler, nicht deinen Mac.

## Handy und iPad ohne Mac

Ein normaler Link zu einem ausgeschalteten Mac reicht nicht. Einmal bei verbundenem Mac die Oberfläche unter einer auf dem Gerät vertrauenswürdigen **HTTPS-Adresse** öffnen, offline bereitstellen und unter **Gerät → Geräte-KI einrichten** das vorhandene Modell auf genau dieses Gerät kopieren. Ungefähr 400 MB Modell plus rund 29 MB Browser-Laufzeit; tatsächliche Größen zeigt die Einrichtung. Erst ein erfolgreicher lokaler Test bestätigt die Eignung des Geräts. Einfaches HTTP zur WLAN-IP erlaubt in Safari typischerweise keine Service Worker und keine vollständige Offline-KI.

Danach können gespeicherte Werkzeuge und lokale Textantworten ohne Mac funktionieren. Fehlender Runtime-Cache, unvollständige Modellteile und beschädigte Metadaten bekommen konkrete Wiederherstellungshinweise. Einmal gespeicherte Daten können vom Browser/System entfernt werden. Mac-Steuerung, die Mac-Stimme und serverseitige Zeitpläne brauchen weiterhin den laufenden Mac. Live-Webseiten und Kameras brauchen Internet. Beliebige alte iPhones/iPads und echtes dauerhaftes Arbeiten im Hintergrund werden nicht versprochen.

## 3D und Modellgrenzen

Qwen benutzt dieselbe kleine vorhandene KI. Komplexe Konstruktionen bleiben Vorentwürfe mit Anleitung, keine geprüften mechanischen Produkte. Ein gezeichnetes Auto ist kein Nachweis, dass Motor, Akku, Lenkung oder Tragfähigkeit physisch funktionieren. Die Identität/Animation ersetzt weder ein größeres Modell noch CAD- oder Physiksimulation.


## Update 11. Dezember: Einrichtung, Handy und eigenes Aktivierungswort

**Einrichtung** fragt einmal nach dem vereinbarten Code (genau klein schreiben). Freigeschaltet werden Konfiguration, App-/Stimmen-/Modelleinrichtung und neue Apple-Verbindungen. Die Prüfung erfolgt im Server, mit begrenzten Fehlversuchen; gespeichert wird nur die erfolgreiche Freischaltung, kein eingegebener Code. Dies ist ein gemeinsamer Einrichtungscode, kein persönliches Internet-Passwort. Bestehende Geräte-Kopplung, Sitzungstoken und Bestätigungen bleiben notwendig. Laufende Aufträge lassen sich auch vor der Freischaltung stoppen.

Die Handy-Ansicht erkennt nun auch Android am Hauptlink. KI-Antworten dürfen länger als zehn Sekunden rechnen; Stoppen bricht die Anfrage weiter ab. Folgefragen erhalten die vorherigen Gesprächsbeiträge ohne doppelte aktuelle Nachricht. Der mobile Antwortweg verwendet die gleiche Gesprächsanweisung und filtert alte Fehlantworten aus dem Kontext. Die Kapazität des vorhandenen kleinen Modells wird dadurch nicht vergrößert. Es wird kein größeres Modell geladen.

Eingabefelder bleiben bei schmalen Ansichten bedienbar, ausgeblendete Ansichten sind zuverlässig ausgeblendet, längere Antworten brechen um und Dialoge sind innerhalb des Bildschirms scrollbar. Mail kann die vorhandene Mikrofon-Sitzung auch auf der Geräteansicht verwenden.

Anrufe benötigen nur die **Zielnummer** im Jarvis-Dialog, kein zusätzliches Feld für die eigene Nummer und kein neues Jarvis-Telefonkonto. Nach Prüfen und Bestätigen öffnet sich die vorhandene Telefon-App. Eine eingerichtete SIM, Telefonanbieter oder ein Telefonkonto bleiben erforderlich und können eine Rufnummer übermitteln. Jarvis stellt keinen anonymen Anschluss bereit. WhatsApp erfordert weiterhin ein eingerichtetes WhatsApp-Konto; ein Kontaktlink startet keinen automatischen Anruf. Normale Telefon-Apps geben dieser Web-App keinen Gesprächston zur KI-Verarbeitung frei. Der Dialog behauptet deshalb keine laufende KI-Telefonverbindung.

Eigenes „Hey Jarvis“: siehe **[Mac-App](MAC-APP.md)**. Vorhandene Thorsten-, Qwen- und Dual-Stimmen bleiben erhalten.


## Persönliche gesprochene Hinweise

Neu unter **Werkzeuge → Persönliche Hinweise**: Jarvis meldet sich nach freiwilliger Einrichtung zu bevorstehenden Apple-Kalenderterminen und neuen Mails mit passenden Wichtigkeitswörtern. Ruhezeiten, Vorlauf, Vorlesen privater Titel, Hintergrundausgabe über Jarvis.app und eine mögliche gesprochene Antwort sind getrennt einstellbar. „Hinweise aus“ beendet den Modus auch im geöffneten Mailfenster. Bestehende Stimmen und die gelbe Oberfläche bleiben erhalten. Siehe [Anleitung und Grenzen](PROAKTIVE-HINWEISE.md).
