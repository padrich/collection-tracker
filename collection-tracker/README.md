# Collection Tracker

Inventory for everything you collect or store, with categories and fields you define
yourself. In English and German. How to use it: [DOCS.md](DOCS.md).

[Beschreibung auf Deutsch](https://github.com/padrich/collection-tracker/blob/main/README.de.md)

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
