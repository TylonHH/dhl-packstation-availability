# DHL Packstation Availability für Home Assistant

![Eigenständiges Symbol der Integration](custom_components/dhl_packstation_availability/brand/icon.png)

Diese inoffizielle HACS-Integration zeigt freie Fächer von DHL-Packstationen und DeinFach-Automaten nach Größe (S, M, L, XL) und gesamt. Sie liest den DHL-Postfinder-Endpunkt ohne Anmeldung oder API-Schlüssel. Jede Station wird alle 15 Minuten abgefragt.

Inspiriert von [flotomation](https://www.instagram.com/flotomation/) und [diesem Instagram-Reel](https://www.instagram.com/reel/DfpWwzBOrSv/).

[In HACS oder Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=TylonHH&repository=dhl-packstation-availability&category=integration). Bis zur Aufnahme in den Suchkatalog lässt sich das Repository über diesen Link als benutzerdefinierte Integration hinzufügen.

In HACS zeigt die Repository-Seite diese Beschreibung und die folgenden Installationsschritte. In Home Assistant erklärt der Einrichtungsdialog Funktion, Intervall und benötigte Angaben. Das eigenständige Symbol erscheint in Home Assistant ab Version 2026.3. Die neue Marketplace-Oberfläche ab Home Assistant 2026.11 unterstützt ebenfalls lokale Integrationssymbole. Ältere HACS-Katalogansichten können weiterhin ein Platzhaltersymbol zeigen.

## Voraussetzungen

- Home Assistant 2024.6 oder neuer
- Zugriff von Home Assistant auf `www.dhl.de`
- Eine Packstation oder ein DeinFach-Automat, für den DHL im Postfinder `liveStatus` mit Fachzahlen liefert
- Für Installation über HACS: [HACS](https://www.hacs.xyz/docs/use/)

## Stationstyp, Postleitzahl und Stationsnummer finden

Öffne den [DHL Standortfinder](https://www.dhl.de/de/privatkunden/dhl-standorte-finden.html) und wähle deine Station. Für die Einrichtung brauchst du den Stationstyp (Packstation oder DeinFach), die fünfstellige Postleitzahl und die dreistellige Stationsnummer. Die persönliche DHL-Postnummer ist **nicht** gemeint.

Die Integration bildet daraus die Kennung für den DHL-Endpunkt. Packstation `202` in `23611` ergibt `1-23611202`, DeinFach `101` in `12345` ergibt `13-12345101`. Führende Nullen der Postleitzahl entfallen in der internen Kennung. Packstation `103` in `01067` ergibt damit `1-1067103`. Im Einrichtungsdialog und bei der Prüfung der DHL-Antwort bleibt die Postleitzahl `01067` erhalten.

## Installation

### HACS

1. In HACS **Drei Punkte → Benutzerdefinierte Repositories** öffnen.
2. Repository-URL `https://github.com/TylonHH/dhl-packstation-availability` eintragen und Typ **Integration** wählen.
3. **DHL Packstation Availability** installieren.
4. Home Assistant neu starten.

### Manuell

Ordner `custom_components/dhl_packstation_availability` nach `<config>/custom_components/` kopieren. Home Assistant neu starten.

## Einrichten

In **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **DHL Packstation Availability** suchen. Stationstyp auswählen (Voreinstellung **Packstation**) und Postleitzahl sowie Stationsnummer eingeben. Für jede weitere Station die Integration erneut hinzufügen. Jede Station hat einen eigenen Endpunkt und eigene Entitäten. Du kannst dieselbe Station nur einmal einrichten. Bereits mit einer Postfinder-ID eingerichtete Stationen funktionieren nach dem Update weiter.

## Auslesen

Pro Station entstehen fünf Fachsensoren: **Freie Fächer S**, **M**, **L**, **XL** und **gesamt**. Entitäts-IDs legt Home Assistant anhand des Stationsnamens fest. Die genaue ID steht unter **Einstellungen → Geräte & Dienste → Entitäten**. Sensorattribute `source_timestamp` und `address` zeigen Zeitpunkt der DHL-Quelldaten und Standortadresse. `0` bedeutet kein freies Fach. Fehlt eine Größe in der DHL-Antwort, ist ihr Sensor `unavailable`; Gesamt ist dann ebenfalls `unavailable`.

Zwei Binärsensoren zeigen, ob DHL den Zugang und die Bedienung als barrierefrei meldet. Meldet DHL keine Barrierefreiheit, zeigen sie **Nein** – wie im DHL-Standortfinder. Nur eine ausdrücklich von DHL gemeldete Prüfung (`..._UNKNOWN` bei der Bedienung) bleibt **Unbekannt**. Die Entitätsdetails erklären bestätigte Angaben. Beide Angaben aktualisieren sich bei demselben Abruf wie die Fachzahlen.

**Fächerkapazität laut DHL** zeigt den Wert `capacity` aus den DHL-Standortdaten, falls vorhanden. Das ist eine Fachzahl und keine garantierte maximale Anzahl gleichzeitig möglicher Pakete. Fehlt ein gültiger Wert, bleibt der Sensor unbekannt.

**Letzte vermutete Leerung** und sieben Sensoren **Vermutete Leerung Ø Montag** bis **Sonntag** schätzen Leerungszeiten aus sprunghaft steigenden freien Fachzahlen. Ein Ereignis zählt nur bei vollständigen Fachzahlen, neuer DHL-Quellzeit, höchstens 30 Minuten Abstand und einem Anstieg um mindestens fünf Fächer beziehungsweise 10 % der DHL-Kapazität (der größere Wert gilt). Ohne Kapazitätsangabe dienen die bisher und aktuell beobachteten freien Fächer als Bezugsgröße. Pro Kalendertag in Deutschland wird höchstens ein Ereignis gezählt. Der Zeitpunkt stammt aus dem DHL-Quellzeitstempel und kann wegen des 15-Minuten-Abrufs vom tatsächlichen Vorgang abweichen.

Die Durchschnittszeiten sind Uhrzeiten (`HH:MM`) in **Europe/Berlin** aus den letzten 90 Tagen. Das Attribut `samples` zeigt, wie viele vermutete Ereignisse für den jeweiligen Wochentag vorliegen. Vor der ersten passenden Beobachtung bleibt der Wert unbekannt. Die Integration speichert Messbasis und Ereignisse pro Station lokal in Home Assistant, auch über Neustarts hinweg; alte DHL-Daten werden nicht rückwirkend ausgewertet. **DHL liefert hier keinen bestätigten Leerungszeitpunkt:** Auch mehrere einzelne Paketabholungen können wie eine Leerung aussehen, und kleinere Leerungen können unerkannt bleiben. Die Werte sind nur eine Orientierung, kein verlässlicher Zeitplan.

**Letzte vermutete Befüllung** und **Vermutete Befüllung Ø Montag** bis **Sonntag** nutzen dieselbe Regel in Gegenrichtung: Die freien Fächer müssen zwischen zwei vollständigen Messungen deutlich sinken. Beide Ereignisarten werden getrennt gespeichert und pro Wochentag gemittelt. `samples` zeigt auch hier die Zahl der Beobachtungen aus 90 Tagen; ohne Beobachtung ist die Uhrzeit unbekannt. **DHL bestätigt damit keine Einlieferung durch einen Zusteller:** Größere Kundeneinlieferungen können denselben Rückgang verursachen. Die Wochentagswerte sind beobachtete Uhrzeiten, keine Wahrscheinlichkeit oder Zusage für eine künftige Befüllung.

Die Fachzahlen sind numerische Messwerte (`state_class: measurement`) mit einer empfohlenen Anzeige ohne Nachkommastellen. Home Assistant kann sie in der Detailansicht als Verlauf darstellen und Minimum, Maximum und Mittelwert als Statistik aufzeichnen, sofern Recorder und Statistikaufzeichnung aktiv sind. Neue Langzeitstatistiken entstehen ab der Erfassung mit dieser Sensorklasse; sie werden nicht rückwirkend aus alten Zustandsdaten ergänzt.

**Anwendung öffnen** auf der Geräteseite führt direkt zur eingerichteten Station im öffentlichen DHL-Standortfinder. Beispiel: [Packstation 202 in 23611](https://www.dhl.de/de/privatkunden/dhl-standorte-finden.html?primaryKeyPF=1-23611202). Der Link enthält die vollständige Stationskennung im Parameter `primaryKeyPF`; es wird keine JSON-Antwort geöffnet.

Beispiel einer Template-Bedingung für mindestens ein XL-Fach (Entitäts-ID anpassen):

```yaml
condition: template
value_template: "{{ states('sensor.parkdeck_freie_facher_xl') | int(0) > 0 }}"
```

Für Benachrichtigungen kannst du in der Home-Assistant-Oberfläche einen **Numerischer Zustand**-Trigger auf den gewünschten Sensor setzen, Schwelle **über 0**.

## Dashboard mit Mushroom

Die Integration lässt sich mit den optionalen [Mushroom-Karten](https://github.com/piitaya/lovelace-mushroom) anzeigen. Zwei fertige YAML-Beispiele zeigen freie Fächer nach Größe, Gesamtzahl, Adresse und Alter der DHL-Daten:

| Ansicht | Darstellung | Beispiel |
| --- | --- | --- |
| Horizontal | Kompakte S/M/L/XL-Chips, die bei wenig Platz in weitere Zeilen umbrechen | [horizontal.yaml](examples/mushroom/horizontal.yaml) |
| Vertikal | Vier Kacheln in zwei Spalten, passend für eine schmale Dashboard-Spalte | [vertical.yaml](examples/mushroom/vertical.yaml) |

Mushroom über HACS installieren und im Browser laden. Dann im gewünschten Beispiel die fünf Platzhalter-Entitätsnamen durch die eigenen Sensoren ersetzen. Den vollständigen YAML-Inhalt unter **Dashboard bearbeiten → Karte hinzufügen → Manuell** einfügen und die Vorschau prüfen. Die Beispiele wurden mit Mushroom **v5.2.3** getestet; die Home-Assistant-Voraussetzungen dieser Mushroom-Version gelten zusätzlich zur Integration.

Es werden keine Helfer, keine Layout Card und kein Card Mod benötigt. `0` und unbekannte Werte sind unterscheidbar; nach 30 Minuten ohne neuen DHL-Quellzeitpunkt erscheint eine Warnung. Die Farben zeigen, ob freie Fächer vorhanden sind, keine prozentuale Auslastung. Ein Klick auf einen Wert öffnet dessen Detailansicht.

[Anleitung, Platzhalter und Layout-Einstellungen](examples/mushroom/README.md). Die Karte wird beim Installieren oder Aktualisieren der Integration nicht automatisch dem Dashboard hinzugefügt.

## Grenzen

Der verwendete Postfinder-Endpunkt ist keine dokumentierte öffentliche API. DHL kann Felder oder Zugriff jederzeit ändern. Live-Fachzahlen sind nur für einen Teil der Stationen verfügbar. Werte können gegenüber der tatsächlichen Belegung verzögert sein. Bei HTTP-Fehlern oder fehlenden Daten werden Sensoren nicht als `0` ausgegeben. Diese Integration stammt nicht von DHL und ermöglicht weder Paketverfolgung noch Fachreservierung oder Öffnen einer Packstation.

Code: [MIT-Lizenz](LICENSE). DHL-Daten und Marken bleiben Eigentum ihrer jeweiligen Inhaber.

Das Symbol zeigt eine generische Fächeranlage ohne DHL- oder Home-Assistant-Logo. Es ist Teil dieses Repositories und kein offizielles Markenzeichen von DHL.

## Versionen und Beiträge

[Versionsverlauf](CHANGELOG.md) und [GitHub-Releases](https://github.com/TylonHH/dhl-packstation-availability/releases) erklären jede veröffentlichte Änderung. Für künftige Änderungen erstellt Release Please automatisch einen Release-Pull-Request mit neuer Version und Changelog. Nach Prüfung merged nur `@TylonHH` diesen Pull Request; dann erstellt die Automatisierung den Tag und das Release. Beiträge sind willkommen. Regeln für Pull Requests stehen in [CONTRIBUTING.md](CONTRIBUTING.md).

## Unterstützen

Wenn dir die Integration gefällt, kannst du ein freiwilliges [Trinkgeld über PayPal](https://www.paypal.me/renew/) dalassen.
