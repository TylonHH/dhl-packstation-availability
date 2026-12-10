# Versionsverlauf

Änderungen erscheinen hier nach Version. Die GitHub-Releases enthalten dieselben Hinweise.

## [0.6.1](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.6.0...v0.6.1) (2026-12-10)


### Fehlerbehebungen

* show missing DHL accessibility as not barrier-free ([#19](https://github.com/TylonHH/dhl-packstation-availability/issues/19)) ([077997b](https://github.com/TylonHH/dhl-packstation-availability/commit/077997ba3edbcd48041f25fc2f8474b27bc4335b))

## [0.6.0](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.5.0...v0.6.0) (2026-12-09)

### Neu: Vermutete Befüllungszeiten

Jede Station erhält acht neue Sensoren:

- **Letzte vermutete Befüllung** zeigt den DHL-Zeitstempel der letzten Beobachtung, bei der die Zahl freier Fächer deutlich gesunken ist.
- **Durchschnittszeit je Wochentag:** Sieben Sensoren zeigen für Montag bis Sonntag die mittlere Uhrzeit in `Europe/Berlin` (`HH:MM`), berechnet aus dem lokalen Verlauf der letzten 90 Tage. Das Attribut `samples` zeigt, wie viele Beobachtungen in den jeweiligen Mittelwert eingehen. Ohne Beobachtung für diesen Wochentag bleibt der Wert **Unbekannt**.

Die Integration vergleicht zwei vollständige Fachmeldungen mit aufsteigenden DHL-Zeitstempeln und höchstens 30 Minuten Abstand. Die Zahl freier Fächer muss um mindestens fünf Fächer **und** mindestens 10 % der Kapazität sinken. Fehlt die Kapazität, dienen die beobachteten freien Fachzahlen als Bezugsgröße. Pro Station und Berliner Kalendertag zählt höchstens eine vermutete Befüllung.

**DHL bestätigt keine Zustellung.** Legen mehrere Kunden kurz nacheinander Pakete ein, kann die Fachzahl genauso sinken. Die angezeigte Uhrzeit gehört zur Beobachtung; sie ist weder ein Zustellnachweis für ein Paket noch ein Fahrplan.

### Bestehende Installationen

In HACS auf **v0.6.0** aktualisieren und Home Assistant neu starten. Die acht Sensoren erscheinen am bestehenden Stationsgerät. Gespeicherte Daten bleiben lesbar; die bisherigen Leerungssensoren und ihre Statistik bleiben erhalten. Die Befüllungsstatistik beginnt mit neuen Beobachtungen. Eine erneute Einrichtung ist nicht nötig.

### Danke

Danke an @TylonHH für die Umsetzung in [PR #17](https://github.com/TylonHH/dhl-packstation-availability/pull/17) und an [flotomation](https://www.instagram.com/flotomation/) für die ursprüngliche Idee zur Integration.

### Prüfung

Je 35 Unit-Tests mit Voluptuous und Probatio sowie vier Integrationstests mit Home Assistant 2026.2.3 in Docker bestanden. CI, HACS und Hassfest waren auf PR #17 grün.

[Vollständiger Versionsvergleich](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.5.0...v0.6.0)

## [0.5.0](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.4.0...v0.5.0) (2026-12-09)

### Neu: Fächerkapazität und vermutete Leerungszeiten

- **Fächerkapazität laut DHL** zeigt, wie viele Fächer DHL für die Station meldet. Das ist keine garantierte Höchstzahl an Paketen. Fehlt eine gültige Angabe, bleibt der Wert **Unbekannt**.
- **Letzte vermutete Leerung** zeigt, wann DHL zuletzt einen passenden Anstieg der freien Fächer gemeldet hat. Sieben weitere Sensoren zeigen für Montag bis Sonntag die durchschnittliche Uhrzeit aus den letzten 90 Tagen in `Europe/Berlin`. Das Attribut `samples` nennt die Zahl der Beobachtungen für den jeweiligen Wochentag.

Die Integration vergleicht zwei vollständige Fachmeldungen mit aufsteigenden DHL-Zeitstempeln und höchstens 30 Minuten Abstand. Der Anstieg muss mindestens fünf Fächer **und** mindestens 10 % der Kapazität betragen. Fehlt die Kapazität, dienen die beobachteten freien Fachzahlen als Bezugsgröße. Pro Station zählt höchstens ein Ereignis je Berliner Kalendertag.

**DHL bestätigt keine Leerung.** Mehrere Kundenabholungen können denselben Anstieg verursachen. Die Uhrzeit bezeichnet die Beobachtung, nicht den tatsächlichen Leerungszeitpunkt; die Mittelwerte sind kein Fahrplan.

### Bestehende Installationen

In HACS auf **v0.5.0** aktualisieren und Home Assistant neu starten. Die neun neuen Sensoren erscheinen am bestehenden Stationsgerät; eine erneute Einrichtung ist nicht nötig. Bis zur ersten passenden Beobachtung bleibt der Leerungszeitpunkt **Unbekannt**. Jeder Wochentag braucht eine eigene Beobachtung. Messbasis und Verlauf bleiben pro Station lokal über Neustarts hinweg erhalten; alte DHL-Daten werden nicht nachträglich eingelesen.

### Danke

Danke an @TylonHH für die Umsetzung in [PR #15](https://github.com/TylonHH/dhl-packstation-availability/pull/15). Die ursprüngliche Idee zur Integration stammt von [flotomation](https://www.instagram.com/flotomation/).

### Prüfung

32 Unit-Tests bestanden jeweils mit Voluptuous und Probatio, vier Integrationstests mit Home Assistant 2026.2.3 in Docker. CI, HACS und Hassfest waren auf PR #15 grün.

[Vollständiger Versionsvergleich](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.4.0...v0.5.0)

## [0.4.0](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.3.0...v0.4.0) (2026-12-09)


### Neue Funktionen

* expose DHL station accessibility ([#13](https://github.com/TylonHH/dhl-packstation-availability/issues/13)) ([0810b99](https://github.com/TylonHH/dhl-packstation-availability/commit/0810b992ab43c01efcc79ca77acad788edea2137)), closes [#8](https://github.com/TylonHH/dhl-packstation-availability/issues/8)

## [0.3.0](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.2.4...v0.3.0) (2026-11-21)


### Neue Funktionen

* support DHL DeinFach lockers ([#11](https://github.com/TylonHH/dhl-packstation-availability/issues/11)) ([8ded788](https://github.com/TylonHH/dhl-packstation-availability/commit/8ded788fe2a091af753a15f21747303dbe1b3cf6))

## [0.2.4](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.2.3...v0.2.4) (2026-11-19)


### Fehlerbehebungen

* show numeric history and link to public station details ([#7](https://github.com/TylonHH/dhl-packstation-availability/issues/7)) ([24b57f6](https://github.com/TylonHH/dhl-packstation-availability/commit/24b57f63b132198aa57b21a394961b5dcfaef714))

## [0.2.3](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.2.2...v0.2.3) (2026-11-18)

### Dashboard-Beispiele mit Mushroom

- **Horizontal:** Kompakte S/M/L/XL-Chips, die bei wenig Platz automatisch umbrechen.
- **Vertikal:** Vier Kacheln in zwei Spalten; die Spaltenzahl lässt sich auf eine oder vier ändern.
- Beide Varianten zeigen freie Fächer, Gesamtzahl, Adresse und den DHL-Datenstand. Unbekannte Werte bleiben von `0` unterscheidbar; nach 30 Minuten ohne neue Quelldaten erscheint eine Warnung.
- Anleitung zum Einsetzen der eigenen Sensoren und Einfügen als manuelle Dashboard-Karte. Keine zusätzlichen Helfer, keine Layout Card und kein Card Mod erforderlich. Die Beispiele wurden mit Mushroom v5.2.3 geprüft.

### Beispiele verwenden

Mushroom über HACS installieren, die fünf Beispiel-Entitätsnamen durch die eigenen DHL-Sensoren ersetzen und die vollständige YAML-Datei als manuelle Karte einfügen:

- [Horizontale Karte](https://github.com/TylonHH/dhl-packstation-availability/blob/v0.2.3/examples/mushroom/horizontal.yaml)
- [Vertikale Karte](https://github.com/TylonHH/dhl-packstation-availability/blob/v0.2.3/examples/mushroom/vertical.yaml)
- [Anleitung und Entitätszuordnung](https://github.com/TylonHH/dhl-packstation-availability/blob/v0.2.3/examples/mushroom/README.md)

Die Karten werden nicht automatisch im Dashboard angelegt. Dieses Release ergänzt Beispiele und Dokumentation; die Abfrage der DHL-Daten und bestehende Entitäten bleiben unverändert. Historische Maximalwerte und eine Erkennung vermuteter Leerungen sind noch nicht enthalten.

### Dokumentation

* add Mushroom dashboard examples ([#5](https://github.com/TylonHH/dhl-packstation-availability/issues/5)) ([ecc10ea](https://github.com/TylonHH/dhl-packstation-availability/commit/ecc10ea09350a8dad485ac7725243c62afc26545))

## [0.2.2](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.2.1...v0.2.2) (2026-11-18)


### Fehlerbehebungen

* keep Packstation setup forms serializable ([#3](https://github.com/TylonHH/dhl-packstation-availability/issues/3)) ([32a68b4](https://github.com/TylonHH/dhl-packstation-availability/commit/32a68b431b9dc2de14c739297dcf365b8ce28874))

## [0.2.1](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.2.0...v0.2.1) (2026-11-14)


### Fehlerbehebungen

* prepare Marketplace catalog validation ([#1](https://github.com/TylonHH/dhl-packstation-availability/issues/1)) ([d3eaffa](https://github.com/TylonHH/dhl-packstation-availability/commit/d3eaffafc3aae48653bf7d51a66747569f3d981a))

## [0.2.0](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.1.1...v0.2.0) (2026-11-13)

### Neue Funktionen

- Packstationen mit fünfstelliger Postleitzahl und dreistelliger Stationsnummer hinzufügen.
- Mehrere Stationen als eigene Einträge mit getrennten Endpunkten und Sensoren nutzen.
- Führende Null der Postleitzahl bei der Eingabe behalten und nur für den DHL-Aufruf entfernen.

### Kompatibilität

- Bereits eingerichtete Stationen funktionieren ohne erneute Einrichtung weiter.

## [0.1.1](https://github.com/TylonHH/dhl-packstation-availability/compare/v0.1.0...v0.1.1) (2026-11-13)

### Darstellung

- Eigenständiges Symbol für Home Assistant ergänzt.
- Beschreibung im Einrichtungsdialog auf Deutsch und Englisch erweitert.
- Anleitung zur Anzeige in HACS und Home Assistant ergänzt.

## [0.1.0](https://github.com/TylonHH/dhl-packstation-availability/releases/tag/v0.1.0) (2026-11-13)

### Erste Version

- Freie Fächer je Größe S, M, L und XL sowie Gesamtzahl als Home-Assistant-Sensoren.
- Einrichtung per Postfinder-ID und Aktualisierung alle 15 Minuten.
- HACS-Installation, deutsche Anleitung und MIT-Lizenz.

Der DHL-Postfinder-Endpunkt ist undokumentiert. Verfügbarkeit und Datenformat können sich ändern.
