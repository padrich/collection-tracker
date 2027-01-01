# Changelog

## 1.3.1

- **The sidebar panel is now visible to non-admin users** (`panel_admin: false`). Before, Home Assistant only showed it to administrators.
- Security note: the app has no login of its own, so every Home Assistant user, including guest accounts, can now open it and change or delete items.

*Deutsch: Das Panel in der Seitenleiste ist jetzt auch für Nicht-Admins sichtbar. Achtung: Alle Home-Assistant-Nutzer, auch Gäste, haben damit vollen Zugriff auf die App.*

## 1.3.0

- **AI instructions for adding items in all 30 templates**, in English and German. New categories get them automatically. For categories you already have: **Edit category → AI instructions → Insert suggestion**.
- Details only you can know (such as condition, status, who it belongs to, or when you froze, read or last played something) are only filled in by the AI if the instructions mention the field.
- Without a photo, the AI no longer fills in what can only be read from the item, such as ISBN, barcode or best-before date. It no longer invents web links.

*Deutsch: Alle 30 Vorlagen bringen KI-Anweisungen für das Erfassen mit. Bei bestehenden Kategorien über «Vorschlag einsetzen» übernehmen.*

## 1.2.0

- **English and German.** The app follows the language of Home Assistant: German if Home Assistant is set to German, English otherwise. This covers the interface, templates, messages, add-on settings, CSV export and the answers of the AI.
- Categories you already have keep their names and fields. They are your data and are not translated.
- The sidebar entry is now called «Collection Tracker», because Home Assistant cannot translate it.
- Documentation in English, with a German version below it.

*Deutsch: Die App richtet sich nach der Sprache von Home Assistant, Deutsch oder sonst Englisch. Bestehende Kategorien bleiben unverändert.*

## 1.1.2

- Times and the change of day follow the time zone of Home Assistant instead of UTC.

## 1.1.0

- **One assistant per category**, modelled on the sommelier of the Wine Tracker: answers questions about your items, recognises photos and suggests adding, changing or deleting items. Nothing is saved until you confirm.
- **AI instructions per category**, separate for adding items and for the assistant. The Wine Tracker's instructions are included for wine («Insert suggestion»).
- «Fill in with AI» also works without a photo, with just the name, and takes into account what is already entered.
- The AI no longer invents purchase dates, prices, locations and ratings, and converts units (750 ml becomes 0.75 l).
- Wine template with taste profile and maturity phases.
- New option for a separate assistant model.

## 1.0.1

- New icon: open box with a book, a record and a brick.
- The project is now called collection-tracker, and the repository address has been updated.
- Description of the differences to the Wine Tracker by xenofex7.

## 1.0.0

- First version: configurable categories and information fields, templates, photos, AI recognition, filters, alerts, history, statistics, backup.
- Modern default design in graphite, white and mint, light and dark.
