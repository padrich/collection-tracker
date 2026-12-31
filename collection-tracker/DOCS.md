# Collection Tracker

[Deutsche Anleitung weiter unten](#deutsch)

## Language

The app follows the language of Home Assistant: German if Home Assistant is set to
German, English otherwise. Reload the page after changing the language. Your own
categories, fields and items stay the way you entered them.

## Categories and fields

**Add category** offers templates and «Custom category». A template is only a
starting point. **Edit category** lets you change everything at any time:

- name, icon, colour, unit (pack, set, bottle …), warning period
- add, rename, move, hide or delete fields
- field type, options and unit
- whether a field appears on the card and is offered as a filter

Only name, quantity and photo are fixed. A hidden field keeps its values. The app
warns you before a deletion or an unsuitable change of type loses values.

| Field type | What it does |
|---|---|
| Expiry date, expiry year | Alerts «Expiring soon» and «Expired» |
| Minimum stock | Alert «Restock» when the quantity is lower |
| Amount | Total value (amount × quantity) in the statistics |
| Drop-down list, tags, yes/no, rating | Breakdown in the statistics |

Deleted items and categories can be brought back right afterwards with «Undo».

## AI

Enter the provider and key on the configuration page of the add-on. Under
**Edit category → AI instructions** you define per category:

- **When adding items:** sent along with «Fill in with AI». Mention the fields by
  name and describe what belongs in them. Details a photo cannot show, such as
  purchase price, location, rating, condition, status or «Lent to», are only filled
  in if you mention the field here.
- **For the assistant:** how it answers. Empty = default.

Every template comes with instructions for adding items. «Insert suggestion» loads
them into an existing category with the same name as the template.

The **assistant** knows the items of one category at a time. The options of a field
decide whether it receives that field («Share with the assistant»). It can suggest
changes; nothing is saved until you confirm. The info icon shows the complete text
the AI receives. Conversations are not part of the backup.

## Home Assistant

`GET /api/summary` returns the number of items and what is expired, expiring soon
or to restock per category. To use it, enter a port under **Network** in the add-on
(e.g. 5060). Note: through this port, the app can be reached in your home network
without a login.

```yaml
rest:
  - resource: http://homeassistant.local:5060/api/summary
    scan_interval: 3600
    sensor:
      - name: "Supplies expiring soon"
        value_template: "{{ value_json.soon }}"
        json_attributes: [categories]
```

## Data

The database and photos are stored in `/share/collection-tracker`, separate from the
Wine Tracker. You can export a backup (ZIP with photos and CSV tables) in the settings.

## Development

```
uv run --no-project --with-requirements requirements.txt python app/app.py
uv run --no-project --with-requirements requirements.txt --with pytest pytest tests
```

## Deutsch

### Sprache

Die App richtet sich nach der Sprache von Home Assistant: Deutsch, wenn Home Assistant
auf Deutsch eingestellt ist, sonst Englisch. Nach einem Wechsel die Seite neu laden.
Eigene Kategorien, Felder und Einträge bleiben, wie du sie erfasst hast.

### Kategorien und Felder

**Kategorie hinzufügen** bietet Vorlagen und «Eigene Kategorie». Eine Vorlage ist
nur ein Startpunkt. Über **Kategorie anpassen** lässt sich jederzeit alles ändern:

- Name, Symbol, Farbe, Einheit (Packung, Set, Flasche …), Vorwarnzeit
- Felder hinzufügen, umbenennen, verschieben, ausblenden oder löschen
- Feldtyp, Auswahlwerte und Einheit
- ob ein Feld auf der Karte erscheint und als Filter angeboten wird

Fest sind nur Name, Menge und Foto. Ein ausgeblendetes Feld behält seine Werte,
beim Löschen oder bei einem unpassenden Typwechsel warnt die App vorher.

| Feldtyp | Besonderheit |
|---|---|
| Ablaufdatum, Ablaufjahr | Hinweis «Läuft bald ab» und «Abgelaufen» |
| Mindestbestand | Hinweis «Nachkaufen», wenn die Menge darunter liegt |
| Betrag | Gesamtwert (Betrag × Menge) in der Statistik |
| Auswahlliste, Schlagwörter, Ja/Nein, Bewertung | Aufschlüsselung in der Statistik |

Gelöschte Einträge und Kategorien lassen sich direkt danach über «Rückgängig»
zurückholen.

### KI

Anbieter und Schlüssel trägst du auf der Konfigurationsseite des Add-ons ein.
Unter **Kategorie anpassen → KI-Anweisungen** bestimmst du pro Kategorie:

- **Beim Erfassen:** wird bei «Mit KI ausfüllen» mitgegeben. Nenne die Felder beim
  Namen und beschreibe, was hinein soll. Was ein Foto nicht zeigen kann, zum Beispiel
  Kaufpreis, Lagerort, Bewertung, Zustand, Status oder «Verliehen an», füllt die KI
  nur aus, wenn du das Feld hier erwähnst.
- **Für den Assistenten:** wie er antwortet. Leer = Standard.

Jede Vorlage bringt Anweisungen für das Erfassen mit. «Vorschlag einsetzen» holt sie
in eine bestehende Kategorie, die gleich heisst wie die Vorlage.

Der **Assistent** kennt jeweils die Einträge einer Kategorie. Bei den Optionen eines
Felds legst du fest, ob er es erhält («Dem Assistenten mitgeben»). Er kann
Änderungen vorschlagen, gespeichert wird erst nach deiner Bestätigung. Das Info-Symbol
zeigt den ganzen Text, den die KI erhält. Unterhaltungen sind nicht Teil der Sicherung.

### Home Assistant

`GET /api/summary` liefert Anzahl, Abgelaufenes, bald Ablaufendes und
Nachzukaufendes pro Kategorie. Dafür im Add-on unter **Netzwerk** einen Port
eintragen (z. B. 5060). Achtung: Über diesen Port ist die App im Heimnetz ohne
Anmeldung erreichbar.

```yaml
rest:
  - resource: http://homeassistant.local:5060/api/summary
    scan_interval: 3600
    sensor:
      - name: "Vorräte bald abgelaufen"
        value_template: "{{ value_json.soon }}"
        json_attributes: [categories]
```

### Daten

Datenbank und Fotos liegen unter `/share/collection-tracker`, getrennt vom Wine
Tracker. Eine Sicherung (ZIP mit Fotos und CSV-Tabellen) gibt es in den Einstellungen.
