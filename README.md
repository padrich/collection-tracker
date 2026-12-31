# Collection Tracker

[Deutsch](README.de.md)

<p align="center">
  <img src="collection-tracker/icon.png" alt="Collection Tracker logo" width="160">
</p>

Home Assistant add-on for everything you collect or store: freezer, LEGO, films,
records, books, medicine cabinet and your own categories with your own fields.
In English and German, following the language of Home Assistant.

## Differences to the Wine Tracker

Collection Tracker grew out of the [Wine Tracker by xenofex7](https://github.com/xenofex7/ha-wine-tracker).
The Wine Tracker manages a wine cellar, Collection Tracker any kind of collection.
Compared with version 1.11.0 of the original.

| | Wine Tracker (xenofex7) | Collection Tracker |
|---|---|---|
| Content | wine only | any number of your own categories |
| Fields | fixed | freely chosen per category, 14 field types |
| Start | empty wine cellar | 30 templates, all editable, or a custom category |
| Unit | bottles | per category (pack, set, bottle …) |
| Alerts | drinking window | «Expiring soon», «Expired» and «Restock» |
| AI photo recognition | wine label | fills in the fields of the category, with your own instructions |
| AI assistant | sommelier for wine | one assistant per category, with your own instructions |
| Statistics | tailored to wine | based on the fields of the category |
| Views | cards, list, grid, table | cards, list, table |
| Default design | «Noir», dark with a rosé accent | «Modern» in graphite, white and mint |
| Languages | seven | English and German, follows Home Assistant |
| Port in the home network | 5050 open | closed by default, access through Home Assistant |
| Data | `/share/wine-tracker` | `/share/collection-tracker` |

**Only the Wine Tracker has:** Vivino search, maturity curve as a chart, globe of wine
regions, saved filters, and it runs as a standalone Docker container with logins.

**Taken over:** the connection to the AI providers, the AI instructions for wine, the
idea of the sommelier and the colour schemes.

Both add-ons run side by side and share no data. Wines from the Wine Tracker cannot
be imported.

## Installation

1. Open the **Add-on Store** in Home Assistant
2. Choose **⋮ → Repositories** at the top right
3. Add `https://github.com/padrich/collection-tracker`
4. Install and start **Collection Tracker**

The app appears in the sidebar as **Collection Tracker**. Usage, sensors and backups
are described in the [documentation](collection-tracker/DOCS.md).

## What else is in this repository

The repository grew out of the Wine Tracker and still contains it, in an adapted
version under [`wine-tracker/`](wine-tracker/). That version can also evaluate several
label photos at once and uses the «Modern» design as well. The original and its
documentation are at [xenofex7](https://github.com/xenofex7/ha-wine-tracker).

## License

MIT, see [LICENSE](LICENSE). Wine Tracker: Copyright (c) 2026 xenofex7.
