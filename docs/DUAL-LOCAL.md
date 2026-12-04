# JARVIS, QWEN und DUAL – lokal und nachvollziehbar

## Ein gemeinsamer Kern

Alle drei Modi verwenden denselben Arbeitsaufbau mit einem zentralen Energiekern und einem gemeinsamen Gespräch. DUAL zeigt einen einzigen Kreis: links Jarvis in Orange, rechts Qwen in Violett. Auch die normale Hauptansicht und der Fokusmodus verwenden diesen Renderer. Moduswechsel lösen eine kurze Partikel- und Überblendanimation aus; reduzierte Bewegung wird respektiert. Sprache, Gedächtnis, Werkzeugfreigaben und echte Auftragszustände bleiben erhalten.

## Benutzung

Die drei Knöpfe **JARVIS MODE**, **QWEN MODE** und **DUAL MODE** stehen oben. Der Wechsel zu Qwen/Jarvis ist eine reine Ansichts- und Identitätswahl: Er benötigt keine Modelldateisuche, laufende KI, Sprachinstallation oder Downloads und spielt keine automatische Begrüßung ab. Die echte lokale KI muss für Antworten laufen; der Ansichtsknopf behauptet keine Bereitschaft. Auch „Öffne Gwen“ wird als Qwen-Ansicht erkannt. „Öffne Dual Mode“ schaltet die Hauptansicht um; es öffnet sich kein zweites Chatfenster. Qwen hat einen violetten Energiekern, Jarvis behält seinen orangefarbenen Kern. Fragen, tatsächliche Werkzeugschritte und Antworten erscheinen im normalen Chat; die vorhandene Spracheingabe bleibt nutzbar. Unter **Verlauf & Wissen** liegt die zusätzliche Verlauf-/Gedächtnisansicht. Einzelne Modi haben eigene gespeicherte Gesprächsverläufe.

DUAL führt reale lokale Modellanfragen nacheinander aus: gegebenenfalls Werkzeugauswahl, dann Jarvis' Plan, Qwens Ausarbeitung und Jarvis' Prüfung. Die Anzeige zeigt tatsächliche Serverereignisse, Antworten, Fehler und Übergaben. Eine Sprachmodell-Prüfung ist kein ausgeführter Programmtest. Zwei getrennte Assistentenkontexte verwenden eine physische llama.cpp-Modellinstanz; es werden keine zwei großen Modelle gleichzeitig geladen. Es handelt sich nicht um zwei verschiedene trainierte Basismodelle.

## Einzelstimmen und ein echter Dual-Mix

Jarvis behält seine bestehenden Thorsten-Dateien und seine bisherige Einzelstimme. Qwen verwendet jetzt **Karlsson low**, einen anderen deutschen Sprecher. Am einfachsten **JARVIS-Einfach-Update.zip** entpacken und **JARVIS-Einfach-einrichten.command** öffnen: Diese eine Datei aktualisiert das vorhandene Projekt und richtet fehlende Stimmen automatisch ein. Alternativ nach einem reinen Programmupdate auf **Stimmen startklar → Stimmen fertig einrichten** tippen. Vorhandene Dateien werden wiederverwendet; mit vorhandener Sprachengine werden ungefähr **67,1 MB** geladen. Fehlt die Engine, installiert derselbe Knopf kompakte, verifizierte Thorsten-/Karlsson-Pakete und die passende Engine. Die Summe aller Downloadobergrenzen beträgt dann höchstens 98 MB. Entpackte Dateien und temporäre Arbeitskopien brauchen mehr Speicherplatz als der Download. Die Stimmen wurden auch als kompakte Int8-Exporte in der Cloud tatsächlich synthetisiert. Die vorhandene verifizierte Sprachengine wird wiederverwendet; keine zusätzliche App, keine Sprach-API. Alte Miro-Dateien werden nicht als Karlsson ausgegeben und bleiben für eine Rücksicherung erhalten.

Qwens Standardprofil spricht etwa sechs Prozent ruhiger bei gleicher Tonhöhe. Eine leichte Höhenabsenkung glättet den Klang; die Verstärkung ist begrenzt. Das Wort **Sir** wird nur für Karlssons Sprachausgabe als **Sör** geschrieben. Im Chat, Verlauf und in exportierten Texten steht weiterhin Sir. Jarvis' Einzelstimme wird dabei nicht verändert. Für Dual wird die Aussprachehilfe auf beide temporären Sprachspuren angewendet.

**Gemeinsame Antwort anhören** verwendet jetzt wirklich Thorsten und Karlsson: Nach zeitlicher Anpassung und Lautstärkeabgleich werden die Sprachspuren mit Mischgewichten **80 % Jarvis und 20 % Qwen** zu einem Mono-Signal kombiniert. Der Mixer ist in Python implementiert; keine NumPy-/SciPy- oder zusätzliche Programminstallation nötig. Die Modelle werden nacheinander geladen, Sprachausgabe und Berechnung sind abbrechbar. Lange Antworten werden in kürzeren Abschnitten gesprochen. Das ist kein neuronal verschmolzenes Stimm-Modell; ein leichter Mehrstimmencharakter ist möglich. Der Energiekern reagiert auf die tatsächliche Ausgabe.

Modellquelle: https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models , Datei `vits-piper-de_DE-karlsson-low.tar.bz2`, SHA256 `5ba231af059746ac2052c9b7d7eaf116e07003dc6948066ab4f40951dca260af`. Originale Modellkarte: https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/karlsson/low/MODEL_CARD . Die Lizenz der früheren Miro-Stimme wird nicht auf Karlsson übertragen; Rechte und Herkunft siehe Originalquelle. Die Modellkarte war aus der Cloud nicht abrufbar. Die Einrichtung ist als ausdrücklicher Download für den privaten Assistenten gestaltet, nicht als Zusage kommerzieller Nutzungsrechte. Keine Modellgewichte sind im Update enthalten.

## Echte Werkzeuge und Freigaben

Die lokale KI kann bis zu drei Werkzeugschritte aus einem festen Katalog verbinden: öffentliche Recherche, konkrete HTTPS-Seite lesen, echten Systemstatus oder Website-Zeitpläne lesen, verbundenen Safari-Tab untersuchen und Browser-/Desktop-Aktionen vorbereiten. Identische Aufrufe werden nicht doppelt ausgeführt; Fehler und offene Freigaben beenden die Werkzeugkette. Das begrenzte Budget hält die Rechenlast auf einem Mac mit 8 GB überschaubar. Auswahl, Argumente und Ergebnisse werden geprüft. Unbekannte Werkzeugbefehle werden verworfen. Ein vorbereiteter Desktop-Ablauf wird erst nach sichtbarer Bestätigung gestartet; keine Modellantwort gilt als Ausführungserfolg. Vorhandene Website-, Code-, 3D- und Videoarbeitsräume bleiben erhalten. Es gibt keinen beliebigen Shell-Zugriff aus Modelltext.

### Mit echten Webseiten arbeiten

1. Die gewünschte öffentliche HTTPS-Seite in **Safari** öffnen.
2. In Jarvis/Qwen auf **Browser verbinden** klicken, den gewünschten Safari-Tab aus der Liste auswählen und ihn ausdrücklich freigeben. Jarvis selbst darf in einem anderen Tab laufen. Falls nötig in Safari unter Einstellungen → Erweitert die Funktionen für Webentwickler anzeigen, dann im Menü Entwickeln **JavaScript von Apple Events erlauben** aktivieren. macOS kann unter Datenschutz & Sicherheit → Automation zusätzlich die Safari-Freigabe für Terminal/Python verlangen.
3. Zu Qwen wechseln und den konkreten Wunsch sagen, etwa „Lies das verbundene Formular und trage in den Betreff Bitte um Rückruf ein“. Qwen liest echte Bedienelemente und bereitet eine einzelne Eingabe vor.
4. **Browseraktion prüfen** zeigt Seite, Ziel und Text. Erst die markierte Bestätigung und **Bestätigen und ausführen** bewirken die Aktion. Danach das Ergebnis in Safari prüfen. Bei Seitennavigation den neuen Tab erneut verbinden.

Die Verbindung und Freigaben liegen nur im Prozessspeicher, benötigen keine Browsererweiterung und enden bei Trennen/Serverneustart. Passwörter, vorhandene Formularwerte und Cookies werden nicht ausgelesen. Gelesene Werkzeugauszüge und Antworten gehören zum lokal gespeicherten Auftragsverlauf; sie werden nicht an einen Cloud-Modellanbieter gesendet. Einmalfreigaben verfallen nach zwei Minuten. Safari bringt bei einer bestätigten Aktion den ausgewählten Tab nach vorne. Texteingaben und echte Klicks sind dort sichtbar; es wird kein Mauszeiger simuliert. Safari prüft vor der Aktion nochmals URL, Fenster, Tab und Ziel; geänderte Ziele werden nicht blind angeklickt. Browserzugriff und Ausführung direkt am Mac bestätigen. Nicht jede Website unterstützt programmgesteuerte DOM-Klicks; Fehler werden angezeigt. Mit `app_inspect` kann die KI außerdem die tatsächlichen Beschriftungen einer laufenden Mac-App über die freigegebenen Bedienungshilfen lesen. Keine Passwortfeldwerte werden gelesen. Für Klicks und Texteingaben bleibt eine Desktop-Freigabe erforderlich. Die Ablaufprüfung zeigt echte gemeldete Schritte und eine Stoppfunktion. Eine kostenlose lokale Modellinstanz kann weiterhin Verständnisfehler machen; die Werkzeuganbindung ersetzt kein stärkeres trainiertes Modell.

Unter **Dokument & Bildschirm** sind UTF-Text, Markdown, CSV und JSON bis 1 MB direkt analysierbar. PDF nur wenn `pdftotext` schon tatsächlich lokal verfügbar ist; sonst TXT-Export verwenden. Extrahierter Text/Ausschnitt und Umfang werden angezeigt. Dokumente werden nicht dauerhaft als Datei gespeichert und nicht an einen Cloud-Modellanbieter gesendet. Die Zusammenfassung wird mit dem lokalen Modell erstellt. Große Dokumente werden begrenzt und abschnittsweise verarbeitet.

Eine Bildschirmaufnahme benötigt eine eigene Bestätigung und die macOS-Bildschirmfreigabe. Ein Bild wird einmalig lokal aufgenommen, mit Apple Vision auf Text/Klassifikationshinweise untersucht und lokal erklärt; die Freigabe endet anschließend. Das ist keine allgemeine multimodale Bildschirmintelligenz. Bestehende optionale Kameraerkennung verwendet denselben begrenzten lokalen Apple-Vision-Weg. Keine versteckte dauerhafte Aufnahme.

## Gedächtnis und Hintergrund

Im Arbeitsraum **Wissen** ausdrücklich zuordnen: Jarvis, Qwen oder gemeinsam. Einträge können gelöscht werden; die zwei Verläufe lassen sich getrennt löschen. Der authentifizierte Besitzer dieses Jarvis-Datenordners und seine bereits gepaarten Geräte teilen diesen Speicher. Nicht als Passwortspeicher verwenden. Die Daten bleiben im bestehenden privaten SQLite-Datenordner.

**Lokale Einrichtung → Tagesbriefing** zeigt tatsächliche offene Erinnerungen und gespeicherte Website-Prüfungen. Ein täglicher Zeitpunkt kann gespeichert werden. Die Uhrzeit richtet sich nach dem Jarvis-Server. Er muss dazu laufen; die Funktion verspricht keine iOS-Hintergrundausführung und keine Push-Nachricht bei ausgeschaltetem Mac. Website-Zeitpläne laufen wie bisher und bleiben pausierbar. Neu: **Bestimmten Text auf der Seite prüfen** meldet, ob ein selbst festgelegter Text gefunden wurde. Beispiel: „Prüfe https://example.com alle 10 Minuten, ob „wieder verfügbar“ dort steht.“ Das ist eine echte Textsuche im öffentlichen HTML, kein Beweis für Lagerbestand, Login-Erfolg oder die Funktion eines Knopfs. Link, Suchtext und Intervall werden vor dem Speichern geprüft und bestätigt.

## Modell und Hardware

Die vorhandene kleine lokale KI bleibt erhalten. Der zusätzliche große Modelldownload ist in der Oberfläche entfernt und am Installationseinstieg gesperrt: Auch ein alter Client kann ihn nicht mehr starten. Die Stimm-Einrichtung ruft keine Sprachmodell-Installation auf. Ein normaler Start mit `python3 -m backend --easy-local` verwendet die bereits installierte Text-KI; eine vollständige neue Text-KI unter 100 MB wird hier nicht versprochen.

Die vereinfachte Stimm-Einrichtung zeigt einen einzigen Downloadknopf und danach die drei Hörtests. Zusätzliche KI-Modelloptionen und doppelte Bestätigungskästchen entfallen. Stimme und Tagesbriefing werden unabhängig geprüft; ein nicht verfügbarer Modellstatus blockiert die Stimme nicht. Auf einem verbundenen Handy/iPad erfolgt die einmalige Einrichtung weiterhin am Mac.


## Aktivierungswörter und mobile Geräte

In einer bereits freigegebenen Mikrofon-Sitzung **Aktivierungswörter** einschalten. „Hey Jarvis“ oder „Hey Qwen“ aktiviert das Gespräch; „Ruhemodus“ wartet wieder auf das Aktivierungswort. Browser-Spracherkennung kann einen kostenlosen Browser-Anbieterdienst benötigen; vollständig offline ist sie nicht zugesichert. Die Audioausgabe selbst bleibt lokal.

Außerhalb der geöffneten App: macOS **Bedienungshilfen → Sprachsteuerung → Befehle** verwenden. „Hey Jarvis“/„Hey Qwen“ können die erstellte Jarvis.app öffnen; die Identität anschließend in Jarvis auswählen. Es wird kein heimlicher systemweiter Wake-Word-Dienst installiert. Betriebssystemfreigaben bleiben manuell.

iPhone/iPad über den vorhandenen gepaarten HTTPS-Zugang verbinden. **Dual** öffnet den Arbeitsraum des laufenden Mac. Ohne Mac bleiben ausdrücklich eingerichtete Geräte-KI und gespeicherte Werkzeuge nutzbar; der neue serverseitige DUAL-Arbeitsraum, Thorsten/Miro und Mac-Steuerung benötigen den laufenden Rechner. Die lokale Geräte-KI muss einmal pro Gerät unter vertrauenswürdigem HTTPS gespeichert und erfolgreich gestartet werden. Nicht jedes alte Apple-Gerät ist kompatibel.

## Prüfstand

Automatisierte Unit- und Browserprüfungen decken lokale Modellaufrufe, Reihenfolge, Werkzeugdaten, Eigentümer-/Speichertrennung, Abbruch, Dokumentextraktion, Briefings und zwei abwechselnd abgespielte WAV-Ausgaben ab. Modellantworten und WAVs in diesen Integrationstests sind kontrollierte Testdaten. Kein Test behauptet echte Mac-/iOS-Ausführung, Qualität der 3B-Antworten oder perfekt menschlichen Klang. Das Produkt verwendet ohne laufende reale Engine keine vorgefertigten KI-Antworten.

## Stimmen und mobile Grenzen

Unter **Stimmen startklar → Qwens Stimme** lassen sich Karlsson und das ruhigere Thorsten-Profil wählen. Thorsten verwendet vorhandene Dateien; Jarvis bleibt unverändert. Das Profil ist kein neu trainierter Sprecher. Dual verwendet die gewählte Quelle als leiseren Anteil.

Handy/iPad bevorzugen im Automatikmodus den verbundenen Mac; **Nur auf diesem Gerät** bleibt lokal. Der mobile Dual-Knopf öffnet bei verbundenem Mac den vollständigen Arbeitsraum. Die spezielle kompakte 3D-/Website-Ergebnisoberfläche ist noch nicht integriert. Der Moduswechsel ersetzt oder vergrößert das vorhandene Sprachmodell nicht.

## Qwen-/Dual-Begleiter statt Qwen

Qwen ist entfernt. Jarvis bietet für Computeraktionen die Knöpfe **Mit Qwen ausführen** und **Mit beiden ausführen**. Bei einem Öffnen-Auftrag wird der kompakte native Begleiter angefordert. Er verwendet die jeweilige Stimme, bleibt über anderen Apps und bewegt sich im Leerlauf behutsam. Schreiben und Verlauf sind ausklappbar, Bildschirmzugriff ist zunächst aus. Die vorhandene Python-Installation muss Tk unterstützen; sonst steht ein Browser-Popup mit klar benannten Einschränkungen bereit.

**Bewege meine Maus** prüft zuerst die Bedienungshilfen. Fehlt die Freigabe: **Bedienungshilfen öffnen**, den von macOS genannten Jarvis-/Python-Prozess erlauben, Freigaben erneut prüfen. Keine Freigabe wird automatisch geändert. Gelesene Browser- oder App-Bedienelemente können weiterhin über die vorhandenen Werkzeuge geprüft und nach Bestätigung angeklickt werden. Der Begleiter macht aus der kleinen KI keinen allgemeinen zuverlässigen Bildschirm-Agenten.

Der Quellcode-Updater sichert bekannte alte Qwen-/Popup-Dateien, entfernt sie mit Prüfsummenprüfung und stellt sie bei einem fehlgeschlagenen Update wieder her. Persönliche Daten und Modelle werden dabei nicht gelöscht.
