# Lokales Qwen auf einem Mac mit 8 GB

> Aktuell: Zusätzliche große Modelldownloads sind wegen der 100-MB-Grenze in der App ausgeschaltet. Die vorhandene Text-KI bleibt erhalten. Stimmen: **Stimmen startklar → Stimmen fertig einrichten**. Die folgenden technischen Angaben zu größeren Modellen sind Archivinformationen.

Das Projekt nutzt **llama.cpp mit einem echten lokalen GGUF-Sprachmodell**, ohne Ollama, kostenpflichtige KI-API oder automatischen Cloud-Ersatz. Das bisherige kleine Qwen2.5-Modell bleibt verwendbar. Die zwei Assistenten können getrennte Verläufe und Aufgaben haben, teilen sich aber aus Speichergründen einen Modellprozess und rechnen nacheinander. Eine zweite sichtbare Identität ist kein Nachweis zweier gleichzeitig geladener großer Modelle.

## Warum hier llama.cpp statt MLX?

llama.cpp ist bereits in der Installation vorhanden und unterstützt die vorhandenen GGUF-Dateien. Der geprüfte Mac-Starter wählt ein Paket für die tatsächliche Architektur. MLX wäre eine weitere Laufzeit mit eigenen Gewichten und Apple-Silicon-Abhängigkeit; dafür wird hier weder ein ungetesteter Installer noch ein zweiter Modellprozess hinzugefügt. Diese Wahl behauptet keinen gemessenen Geschwindigkeitsvorteil gegenüber MLX.

## Optionales stärkeres Profil

Vorbereitet ist **Qwen2.5-3B-Instruct, Q4_K_M**, ausschließlich aus dem offiziellen Repository [Qwen/Qwen2.5-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF). Die bisherigen kleinen Gewichte werden nicht überschrieben.

- Ungefähr 2 GB zusätzlicher Download, genaue Größe aus offiziellen Metadaten. Das Profil akzeptiert maximal 2,7 GB Gewichte. Zusätzlich müssen 750 MB für freien Arbeitsraum verfügbar sein. Der tatsächliche Arbeitsspeicherverbrauch hängt von Runtime, Betriebssystem und anderen Apps ab; ein leistungsfähigerer 8-GB-Mac ist keine Garantie für jede komplexe Aufgabe.
- Keine große Datei wird beim normalen Start oder durch Öffnen des Status heruntergeladen. Erst ein ausdrücklich bestätigter Installationsaufruf darf laden.
- Vor dem Download werden Modell-Repository, feste Git-Revision, Dateiname, Größe und LFS-SHA256 geprüft. Heruntergeladen wird von dieser festen Revision, nicht vom beweglichen `main`-Link. Anschließend werden tatsächliche Dateigröße, GGUF-Kennung und vollständige SHA256 nochmals geprüft.
- Fehlen passende offizielle Metadaten, ist die Quelle gesperrt oder schlägt die Prüfung fehl, stoppt die Einrichtung. Es wird kein anderes, größeres oder ungeprüftes Modell ersetzt.
- Die Dateiquelle ist kostenlos erreichbar, soweit der Anbieter sie bereitstellt. Nutzungs- und Lizenzbedingungen stehen auf der offiziellen Modellseite; diese Implementierung erteilt keine zusätzlichen Rechte und behauptet keine bestimmte Lizenz.
- Nach einer Profiländerung muss Jarvis vollständig beendet und neu gestartet werden. Erst dann lädt der vorhandene Starter das ausgewählte Modell. Die Auswahl ist kein Nachweis, welches Modell ein schon laufender fremder Server geladen hat.

In der Cloud war `huggingface.co` durch die Netzwerkfreigabe gesperrt. Deshalb wurden **weder eine konkrete aktuelle 3B-Prüfsumme noch der echte Download oder die native Mac-Ausführung hier bestätigt**. Die Installation löst diese Angaben auf dem Mac aus der offiziellen Quelle auf und prüft sie vor dem Einsatz. Automatisierte Tests verwenden klar gekennzeichnete Metadaten-/Download-Fixtures; keine echten großen Gewichte.

## Speicher- und Parallelitätsgrenzen

Der Startbefehl bindet nur an `127.0.0.1`, Kontext 4096 Token, genau einen parallelen Slot, maximal vier CPU-Threads und Batch/Microbatch 128. Der normale mmap-Mechanismus der Runtime bleibt erhalten. Bestehende Prozesse werden nicht beendet, um einen belegten Port freizumachen. Mehrere gleichzeitig angeforderte echte Textgenerierungen werden mit einem sichtbaren Belegt-Fehler abgewiesen; Gesundheitsabfragen warten nicht auf eine lange Antwort. Zusammenarbeit muss ihre Aufträge nacheinander stellen.

Das optionale Modell wird beim Start erneut vollständig geprüft. Ein Installationsabbruch wird zwischen Metadaten, Download und Prüfung berücksichtigt. Ein schon laufender, zeitlich begrenzter curl-Download kann erst zu Ende gehen, bevor das Abbruchsignal verarbeitet wird; die bisherige Modellauswahl bleibt bis zur erfolgreichen Prüfung erhalten.

Die optionale 3B-Datei ist **nicht** das mobile Browser-Modell. Die bestehende Übertragung an iPhone/iPad bleibt auf das vorhandene kleine Modell begrenzt. Ein großes Modell wird nicht heimlich auf ein Handy kopiert.
