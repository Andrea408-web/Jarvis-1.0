# Spotify mit Profil und Wiedergabe in Jarvis

Die Schaltfläche **Spotify verbinden** ist in der normalen Jarvis-Ansicht im Audio-Bereich und im Arbeitsmodus erreichbar. Für ganze Songs im eingebauten Web-Playback-Player brauchst du Spotify Premium, eine für deinen Nutzer freigegebene Spotify-App und einen Browser mit Unterstützung für das offizielle Spotify-SDK. Spotify kann zusätzliche Entwicklungsmodus- oder Kontobeschränkungen anwenden. Diese werden nicht umgangen.

## Einmalig die App registrieren

1. Öffne Jarvis direkt am Mac und tippe auf **Spotify verbinden**. Klappe bei Bedarf **Einmalige Spotify-App-Einrichtung** auf.
2. Öffne über den Link das offizielle [Spotify Developer Dashboard](https://developer.spotify.com/dashboard). Melde dich dort bei Spotify an und registriere eine App für Web API / Web Playback SDK.
3. Kopiere den **Rückleitungs-Link aus Jarvis** und trage ihn genau in die Redirect-URI-Einstellungen der Spotify-App ein. Beim normalen Mac-Starter lautet er `http://127.0.0.1:8765/api/spotify/callback`. Ein abweichender Jarvis-Port braucht den entsprechend angezeigten Link. `localhost` und `127.0.0.1` sind dabei nicht austauschbar.
4. Kopiere die öffentliche **Client-ID** aus dem Dashboard in Jarvis. Sie ist eine App-Nummer, kein Passwort. Kein Client-Secret eingeben.
5. Tippe auf **Spotify verbinden**. Erlaube das Anmeldefenster, melde dich ausschließlich bei Spotify an und prüfe die dort gezeigten Freigaben. Die Spotify-App muss deinen Nutzer zulassen.
6. In Jarvis erscheint dein Profil. Tippe einmal auf **Audio in Jarvis aktivieren**. Diese Browserfreigabe lässt sich nicht zuverlässig durch einen gesprochenen Befehl ersetzen.

Die erste Anmeldung wird derzeit über den normalen lokalen HTTP-Server am Mac unterstützt. Die gekoppelte Handy-/HTTPS-Ansicht ist hierfür nicht freigeschaltet. Nach einem Jarvis-Serverneustart ist eine neue Verbindung nötig. Die Client-ID kannst du erneut einfügen; wer den Starter selbst konfiguriert, kann alternativ die öffentliche App-Nummer über `JARVIS_SPOTIFY_CLIENT_ID` bereitstellen. Eine App musst du dafür nicht jedes Mal neu anlegen.

## Titel hören und steuern

Nach der Verbindung sucht ein Titelbefehl wie **„Spiel [Titel] von [Interpret]“** direkt bei Spotify. Bei einem eindeutig passenden Treffer wird genau dessen Spotify-Track-ID für den Jarvis-Player angefordert. Bei mehreren passenden Titeln zeigt Jarvis eine Auswahl. Die kleine Spotify-Leiste zeigt erst dann Wiedergabe, wenn das offizielle SDK einen entsprechenden Status meldet. Eine bloß angenommene API-Anfrage ist kein Nachweis hörbarer Wiedergabe.

**Musik Pause**, **Musik weiter**, **Musik leiser** und **Musik stoppen** steuern diesen Player. Das Profil kannst du über Spotify öffnen. Eine bestimmte Spotify-Track-URL kann ebenfalls als Titel verwendet werden. Öffentliche Album-/Playlist-Einbettungen bleiben der bisherige separate Weg; dafür gelten Spotifys Einbettungsregeln.

## Daten und Trennen

Jarvis verwendet den offiziellen Authorization-Code-Flow mit PKCE und einmaligem, ablaufendem State. Ein Client-Secret wird nicht benötigt. Profilname, Profilbildadresse, Kontotyp und Zugangstokens bleiben nur im Arbeitsspeicher des laufenden Servers. Der Jarvis-Code schreibt Spotify-Zugangstokens, Profile und Musiklisten weder in Jarvis-Dateien noch in den Chatverlauf oder in Browser-localStorage. Spotify selbst verwaltet seine Anmeldecookies und verarbeitet die Wiedergabe wie üblich.

Der Browser bekommt nur den für das offizielle SDK notwendigen kurzlebigen Access-Token. Der Refresh-Token bleibt im Server. Die App fragt die für Profil/SDK und Wiedergabe nötigen Spotify-Freigaben an; eine von der Profilantwort gelieferte E-Mail wird nicht in das angezeigte Jarvis-Profil übernommen. Diese Daten gehen nicht an das Sprachmodell.

**Verbindung trennen** entfernt die Kontositzung aus Jarvis und trennt den SDK-Player. Eine allgemeine App-Freigabe kannst du zusätzlich direkt in deinem Spotify-Konto unter den verbundenen Apps widerrufen. Protected-Media-, Browser- oder Spotify-Sperren lassen sich nicht mit einem Prompt reparieren.

## Prüfstand

Automatisierte Tests prüfen State/PKCE, Callback, Sitzungszuordnung, Token-Erneuerung, Premium-Prüfung, Titelsuche, exakte Track-/Device-Anfragen und die UI-Steuerung. Sie verwenden synthetische Kontodaten und SDK-Ereignisse. Ein echtes Spotify-Konto wurde hier nicht angemeldet; Live-Verfügbarkeit, Developer-App-Zulassung und geschützte Audiowiedergabe müssen nach der Einrichtung am Mac geprüft werden.
