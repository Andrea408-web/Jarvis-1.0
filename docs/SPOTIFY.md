# Spotify-Karten ohne Kontoverbindung

Der normale Musikablauf braucht keine Spotify-Verbindung. Wähle „Einzelner Song“, nenne Titel und Interpret oder füge einen Spotify-Link ein. Siehe [Musik bedienen](MUSIK-VIDEO.md).

Jarvis sucht öffentliche Tracklinks und zeigt die offizielle Spotify-Karte. Wenn die Suche nichts findet, öffne über die angezeigte Schaltfläche Spotify und kopiere den Songlink zurück. Play wird direkt in der Karte bedient. Anmeldung, Vorschau oder vollständige Wiedergabe bestimmt Spotify; eine Einbettung ist keine Zusage eines kompletten Songs.

## Bestehende optionale Kontointegration

Die frühere PKCE-/SDK-Implementierung bleibt zur Kompatibilität im Quellcode und hat eigene Sicherheitsprüfungen. Sie wird von der normalen Musikoberfläche und von Songbefehlen nicht geladen oder gestartet. Eine Client-ID, ein Developer-Konto und der Verbindungsdialog sind für den aktuellen Ablauf nicht nötig. Öffentliche Spotify-Inhalte werden erst nach entsprechender Auswahl geladen.
