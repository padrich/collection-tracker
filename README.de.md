# Collection Tracker

[English](README.md)

<p align="center">
  <img src="collection-tracker/icon.png" alt="Collection Tracker Logo" width="160">
</p>

Home-Assistant-Add-on für alles, was sich sammeln oder lagern lässt: Tiefkühler,
LEGO, Filme, Schallplatten, Bücher, Hausapotheke und eigene Kategorien mit
eigenen Feldern.

## Unterschiede zum Wine Tracker

Collection Tracker ist aus dem [Wine Tracker von xenofex7](https://github.com/xenofex7/ha-wine-tracker)
entstanden. Der Wine Tracker verwaltet einen Weinkeller, Collection Tracker
beliebige Sammlungen. Verglichen ist mit Version 1.11.0 des Originals.

| | Wine Tracker (xenofex7) | Collection Tracker |
|---|---|---|
| Inhalt | nur Wein | beliebig viele eigene Kategorien |
| Felder | fest vorgegeben | pro Kategorie frei wählbar, 14 Feldtypen |
| Einstieg | leerer Weinkeller | 30 Vorlagen, alle änderbar, oder eigene Kategorie |
| Einheit | Flaschen | pro Kategorie (Packung, Set, Flasche …) |
| Hinweise | Trinkfenster | «Läuft bald ab», «Abgelaufen» und «Nachkaufen» |
| KI-Fotoerkennung | Weinetikett | füllt die Felder der jeweiligen Kategorie aus, mit eigenen Anweisungen |
| KI-Assistent | Sommelier für Wein | ein Assistent pro Kategorie, mit eigenen Anweisungen |
| Statistik | auf Wein zugeschnitten | richtet sich nach den Feldern der Kategorie |
| Ansichten | Karten, Liste, Raster, Tabelle | Karten, Liste, Tabelle |
| Standarddesign | «Noir», dunkel mit Rosé-Akzent | «Modern» in Graphit, Weiss und Mint |
| Sprachen | sieben | Deutsch und Englisch, je nach Home Assistant |
| Port im Heimnetz | 5050 offen | standardmässig geschlossen, Zugriff über Home Assistant |
| Daten | `/share/wine-tracker` | `/share/collection-tracker` |

**Das kann nur der Wine Tracker:** Vivino-Suche, Reifekurve als Grafik, Globus der
Weinregionen, gespeicherte Filter, Betrieb als eigenständiger Docker-Container
mit Logins.

**Übernommen:** die Anbindung der KI-Anbieter, die KI-Vorgaben für Wein,
das Prinzip des Sommeliers und die Farbschemas.

Beide Add-ons laufen nebeneinander und teilen keine Daten. Weine aus dem Wine
Tracker lassen sich nicht importieren.

## Installation

1. In Home Assistant den **Add-on Store** öffnen
2. Oben rechts **⋮ → Repositories** wählen
3. `https://github.com/padrich/collection-tracker` hinzufügen
4. **Collection Tracker** installieren und starten

Die App erscheint in der Seitenleiste unter **Collection Tracker**. Bedienung, Sensoren
und Datensicherung stehen in der [Anleitung](collection-tracker/DOCS.md).

## Was sonst in diesem Repository liegt

Das Repository ist aus dem Wine Tracker hervorgegangen und enthält ihn weiterhin,
unter [`wine-tracker/`](wine-tracker/) in einer angepassten Fassung. Sie kann
zusätzlich mehrere Etikettenfotos auf einmal auswerten und nutzt ebenfalls das
Design «Modern». Das Original und seine Dokumentation gibt es bei
[xenofex7](https://github.com/xenofex7/ha-wine-tracker).

## Lizenz

MIT, siehe [LICENSE](LICENSE). Wine Tracker: Copyright (c) 2026 xenofex7.
