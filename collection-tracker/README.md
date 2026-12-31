# Collection Tracker

Inventar für alles, was sich sammeln oder lagern lässt, mit frei definierbaren
Kategorien und Feldern. Bedienung: [DOCS.md](DOCS.md).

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
| Sprachen | sieben | nur Deutsch (Schweizer Schreibung) |
| Port im Heimnetz | 5050 offen | standardmässig geschlossen, Zugriff über Home Assistant |
| Daten | `/share/wine-tracker` | `/share/collection-tracker` |

**Das kann nur der Wine Tracker:** Vivino-Suche, Reifekurve als Grafik, Globus der
Weinregionen, gespeicherte Filter, Betrieb als eigenständiger Docker-Container
mit Logins.

**Übernommen:** die Anbindung der KI-Anbieter, die KI-Vorgaben für Wein,
das Prinzip des Sommeliers und die Farbschemas.

Beide Add-ons laufen nebeneinander und teilen keine Daten. Weine aus dem Wine
Tracker lassen sich nicht importieren.
