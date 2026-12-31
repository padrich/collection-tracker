"""English texts. German is the source language: code and templates are written
in German, and `tr` looks the English version up here.

The tests fail when a text has neither a translation nor an entry in SAME.
"""
import copy

import prompts
from scan_prompts import scan_text


def pick_language(*candidates):
    """German for any German variant (gsw: Swiss German), English for everything else."""
    tag = next((c for c in candidates if c), "")
    return "de" if tag.strip().lower().replace("_", "-").split("-")[0].split(",")[0] in ("de", "gsw") else "en"


def tr(text, lang, **values):
    text = text if lang == "de" else EN.get(text, text)
    return text.format(**values) if values else text


MESSAGES = {
    "Ungültige Anfrage": "Invalid request",
    "{label} fehlt": "{label} is missing",
    "{label} ist zu lang (max. {limit} Zeichen)": "{label} is too long (max. {limit} characters)",
    "{label}: ganze Zahl von {low} bis {high} erwartet": "{label}: whole number from {low} to {high} expected",
    "Ungültige Felder": "Invalid fields",
    "Feldname": "Field name",
    "Feld «{label}»: unbekannter Typ": "Field “{label}”: unknown type",
    "Feld «{label}»: ungültiger Schlüssel": "Field “{label}”: invalid key",
    "Feld «{label}»: ungültige Auswahl": "Field “{label}”: invalid options",
    "Feld «{label}»: mindestens ein Auswahlwert nötig": "Field “{label}”: at least one option is needed",
    "Auswahlwert": "Option",
    "Einheit": "Unit",
    "Unbekanntes Symbol": "Unknown icon",
    "Ungültige Farbe": "Invalid colour",
    "Name der Kategorie": "Category name",
    "Einheit (Einzahl)": "Unit (singular)",
    "Einheit (Mehrzahl)": "Unit (plural)",
    "Bezeichnung des Namensfelds": "Label of the name field",
    "Vorwarnzeit": "Warning period",
    "KI-Anweisung": "AI instructions",
    "Assistenten-Anweisung": "Assistant instructions",
    "Kategorie nicht gefunden": "Category not found",
    "Dabei gehen gespeicherte Werte verloren": "Saved values would be lost",
    "Ungültige Reihenfolge": "Invalid order",
    "Ungültige Daten": "Invalid data",
    "«{label}»: Wert passt nicht zum Typ {type}": "“{label}”: the value does not fit the type {type}",
    "Ungültiges Bild": "Invalid photo",
    "Menge": "Quantity",
    "Änderung": "Change",
    "Eintrag nicht gefunden": "Item not found",
    "Kein Bild erhalten": "No photo received",
    "Das Bild konnte nicht gelesen werden (JPG, PNG, WebP oder GIF)":
        "The photo could not be read (JPG, PNG, WebP or GIF)",
    "Nicht gefunden": "Not found",
    "Bild nicht gefunden": "Photo not found",
    "Kein KI-Anbieter eingerichtet": "No AI provider configured",
    "Zuerst ein Foto oder einen Namen erfassen": "Add a photo or a name first",
    "Die KI-Erkennung ist fehlgeschlagen ({error}). Details stehen im Add-on-Protokoll.":
        "AI recognition failed ({error}). See the add-on log for details.",
    "Unterhaltung nicht gefunden": "Conversation not found",
    "Die KI hat nicht geantwortet ({error}). Details stehen im Add-on-Protokoll.":
        "The AI did not answer ({error}). See the add-on log for details.",
    "Nachricht": "Message",
    "Was zeigt dieses Foto?": "What does this photo show?",
    "Der Assistent antwortet noch": "The assistant is still answering",
    "Nachricht nicht gefunden": "Message not found",
    "Dieser Vorschlag ist bereits erledigt": "This suggestion has already been handled",
    "Ja": "Yes",
    "Nein": "No",
    "tabellen": "tables",
    "sammlungen": "collections",
    "Keine Datei erhalten": "No file received",
    "Das ist keine Sicherung des Collection Trackers": "This is not a Collection Tracker backup",
    "Kennung": "ID",
    "Die Datei ist keine gültige Sicherung. Es wurde nichts importiert.":
        "The file is not a valid backup. Nothing was imported.",
}

FIELD_TYPE_NAMES = {
    "Mehrzeiliger Text": "Multi-line text", "Zahl": "Number", "Betrag": "Amount", "Auswahlliste": "Drop-down list",
    "Schlagwörter (mehrere)": "Tags (several)", "Ja / Nein": "Yes / No", "Bewertung (Sterne)": "Rating (stars)",
    "Datum": "Date", "Jahr": "Year", "Ablaufdatum (mit Warnung)": "Expiry date (with warning)",
    "Ablaufjahr (mit Warnung)": "Expiry year (with warning)",
    "Mindestbestand (mit Warnung)": "Minimum stock (with warning)",
}

CATALOG = {
    # Groups
    "Essen & Trinken": "Food & drink", "Medien": "Media", "Spiel & Spass": "Games & fun", "Sammeln": "Collecting",
    "Haushalt & Alltag": "Home & everyday life",
    # Templates
    "Tiefkühler": "Freezer", "Vorratskammer": "Pantry", "Wein": "Wine", "Spirituosen": "Spirits", "Bier": "Beer",
    "Kaffee & Tee": "Coffee & tea", "Gewürze": "Spices", "DVDs & Blu-rays": "DVDs & Blu-rays",
    "Schallplatten": "Vinyl records", "Bücher": "Books", "Comics & Manga": "Comics & manga",
    "Videospiele": "Video games", "Brettspiele": "Board games", "Sammelkarten": "Trading cards", "Münzen": "Coins",
    "Briefmarken": "Stamps", "Modellautos & Modelle": "Model cars & models", "Uhren & Schmuck": "Watches & jewellery",
    "Hausapotheke": "Medicine cabinet", "Geräte & Garantien": "Devices & warranties", "Werkzeug": "Tools",
    "3D-Druck-Filament": "3D printing filament", "Pflanzen": "Plants", "Kleider & Schuhe": "Clothes & shoes",
    "Parfum & Kosmetik": "Perfume & cosmetics", "Gutscheine & Tickets": "Vouchers & tickets",
    "Keller & Estrich": "Basement & attic",
    "Was liegt wo, seit wann und wie lange noch gut?": "What is where, since when, and how long will it keep?",
    "Mit Haltbarkeit und Mindestbestand zum Nachkaufen.": "With best-before dates and minimum stock for restocking.",
    "Weinkeller mit Trinkfenster, Geschmacksprofil und Sommelier.":
        "Wine cellar with drinking window, taste profile and sommelier.",
    "Damit du weisst, was in welcher Kiste steckt.": "So you know what is in which box.",
    # Name labels
    "Produkt": "Product", "Sorte": "Variety", "Gewürz": "Spice", "Titel": "Title", "Albumtitel": "Album title",
    "Set-Name": "Set name", "Motiv": "Motif", "Kartenname": "Card name", "Bezeichnung": "Name", "Modell": "Model",
    "Medikament": "Medicine", "Gerät": "Device",
    # Shared fields
    "Lagerort": "Location", "Bewertung": "Rating", "Notizen": "Notes", "Gekauft am": "Purchased on",
    "Gekauft bei": "Purchased at", "Kaufpreis": "Purchase price", "Verliehen an": "Lent to",
    "Aktueller Wert": "Current value", "Zustand": "Condition", "Art": "Type", "Typ": "Type", "Marke": "Brand",
    "Haltbar bis": "Best before", "Mindestbestand": "Minimum stock", "Geöffnet am": "Opened on", "Preis": "Price",
    "Herkunft": "Origin", "Inhalt": "Contents", "Gewicht": "Weight", "Farbe": "Colour", "Grösse": "Size",
    "Hersteller": "Manufacturer", "Seriennummer": "Serial number", "Garantie bis": "Warranty until",
    "Passt zu": "Goes with", "Alkohol": "Alcohol", "Aromen": "Aromas", "Erscheinungsjahr": "Release year",
    "Regal": "Shelf", "EAN / Barcode": "EAN / barcode", "Interpret": "Artist", "Titelliste": "Track list",
    "Katalognummer": "Catalogue number", "Altersfreigabe": "Age rating", "Sprache": "Language", "Verlag": "Publisher",
    "Autor/in": "Author", "Teile": "Pieces", "Vollständig": "Complete", "Land": "Country", "Nennwert": "Face value",
    "Durchmesser": "Diameter", "Standort": "Location", "Gehört": "Belongs to", "Füllstand": "Fill level",
    "Link zur Anleitung": "Link to the manual",
    # Food & drink
    "Eingefroren am": "Frozen on", "Gewicht pro Packung": "Weight per pack",
    "Portionen pro Packung": "Servings per pack", "Schublade / Fach": "Drawer / compartment",
    "Selbst gemacht": "Homemade", "Zubereitung": "Preparation", "Regal / Fach": "Shelf / compartment",
    "Allergene": "Allergens", "Jahrgang": "Vintage", "Produzent": "Producer", "Rebsorten": "Grape varieties",
    "Trinken ab": "Drink from", "Trinken bis": "Drink until", "Flaschengrösse": "Bottle size", "Körper": "Body",
    "Säure": "Acidity", "Süsse": "Sweetness", "Phase Jugend": "Youth phase", "Phase Reife": "Maturity phase",
    "Phase Höhepunkt": "Peak phase", "Phase Abklingen": "Decline phase", "Destillerie / Marke": "Distillery / brand",
    "Alter": "Age", "Fassart": "Cask type", "Bierstil": "Beer style", "Brauerei": "Brewery", "Bittere": "Bitterness",
    "Rösterei / Marke": "Roastery / brand", "Röstgrad": "Roast level", "Geröstet am": "Roasted on",
    "Mahlgrad / Rezept": "Grind size / recipe", "Schärfe": "Heat",
    # Media
    "Regie": "Director", "Besetzung": "Cast", "Laufzeit": "Running time", "Sprachen": "Languages",
    "Regionalcode": "Region code", "Staffel": "Season", "Gesehen": "Watched", "Anzahl Discs": "Number of discs",
    "Digitalisiert": "Digitised", "Geschwindigkeit": "Speed", "Pressjahr": "Pressing year",
    "Originaljahr": "Original year", "Pressung / Land": "Pressing / country", "Vinylfarbe": "Vinyl colour",
    "Zustand Platte": "Record condition", "Zustand Hülle": "Sleeve condition", "Zuletzt gereinigt": "Last cleaned",
    "Discogs-Link": "Discogs link", "Lesestatus": "Reading status", "Reihe": "Series", "Band": "Volume",
    "Seiten": "Pages", "Gelesen am": "Read on", "Serie": "Series", "Nummer / Band": "Number / volume",
    "Zeichnung": "Artwork", "Variant / Erstausgabe": "Variant / first edition",
    "Grading (z. B. CGC)": "Grading (e.g. CGC)", "Gelesen": "Read",
    # Games
    "Set-Nummer": "Set number", "Themenwelt": "Theme", "Minifiguren": "Minifigures", "Fehlende Teile": "Missing pieces",
    "Karton vorhanden": "Box available", "Anleitung vorhanden": "Instructions available",
    "Nicht mehr erhältlich (EOL)": "Retired (EOL)", "Plattform": "Platform",
    "Entwickler / Publisher": "Developer / publisher", "Spieleranzahl": "Number of players",
    "Umfang": "Completeness", "Spielzeit": "Playtime", "Spieler min.": "Min. players", "Spieler max.": "Max. players",
    "Spieldauer": "Playing time", "Alter ab": "Age from", "Komplexität": "Complexity", "Kooperativ": "Cooperative",
    "Erweiterung zu": "Expansion for", "Zuletzt gespielt": "Last played", "Masse": "Dimensions",
    "Schwierigkeit": "Difficulty", "Fertiggestellt am": "Finished on",
    # Collecting
    "Spiel / Serie": "Game / series", "Kartennummer": "Card number", "Seltenheit": "Rarity",
    "Grading-Firma": "Grading company", "Grading-Note": "Grade", "Ordner / Box": "Binder / box",
    "Prägejahr": "Year of minting", "Prägestätte": "Mint", "Feingehalt": "Fineness", "Auflage": "Mintage",
    "Zertifikat vorhanden": "Certificate available", "Ausgabejahr": "Year of issue",
    "Michel- / Zumstein-Nr.": "Catalogue no. (Michel, Scott …)", "Zähnung": "Perforation",
    "Serie / Satz": "Series / set", "Album / Seite": "Album / page", "Vorbild-Marke": "Original make",
    "Massstab": "Scale", "Baujahr Vorbild": "Year of the original", "Artikelnummer": "Item number",
    "Limitierung": "Limited edition", "Originalverpackung": "Original packaging", "Referenz": "Reference",
    "Uhrwerk": "Movement", "Baujahr": "Year of manufacture", "Letzter Service": "Last service",
    "Nächster Service": "Next service", "Box und Papiere": "Box and papers", "Versichert": "Insured",
    # Home
    "Anwendung": "Used for", "Verfall": "Expiry date", "Wirkstoff": "Active ingredient", "Stärke": "Strength",
    "Für wen": "For whom", "Dosierung laut Packung / Arzt": "Dosage as per package / doctor",
    "Beleg vorhanden": "Receipt available", "Letzte Wartung": "Last maintenance",
    "IP / Netzwerkname": "IP / network name", "Grösse / Mass": "Size / dimensions", "Akkusystem": "Battery system",
    "Restgewicht": "Remaining weight", "Düsentemperatur": "Nozzle temperature", "Betttemperatur": "Bed temperature",
    "Zuletzt getrocknet": "Last dried", "Shop-Link": "Shop link", "Botanischer Name": "Botanical name",
    "Licht": "Light", "Giessen": "Watering", "Zuletzt gedüngt": "Last fertilised", "Zuletzt umgetopft": "Last repotted",
    "Umtopfen fällig": "Repotting due", "Topfgrösse": "Pot size", "Giftig für Haustiere": "Toxic to pets",
    "Saison": "Season", "Pflegehinweise": "Care instructions", "Duftnoten": "Fragrance notes",
    "Verbrauchen bis": "Use by", "Anbieter": "Provider", "Restwert": "Remaining value", "Gültig bis": "Valid until",
    "Code / Nummer": "Code / number", "Geschenkt von": "Gift from", "Aufbewahrt in": "Kept in",
    "Kistennummer": "Box number", "Raum / Regal": "Room / shelf", "Gebraucht im": "Needed in",
    "Entscheid": "Decision", "Eingelagert am": "Stored on",
    # Options
    "Anderes": "Other", "Anderer": "Other", "Andere": "Other", "Mittel": "Medium",
    "Neu / OVP": "New / sealed", "Sehr gut": "Very good", "Gut": "Good", "Gebraucht": "Used",
    "Beschädigt": "Damaged",
    "Fleisch": "Meat", "Fisch": "Fish", "Gemüse": "Vegetables", "Früchte": "Fruit", "Brot & Gebäck": "Bread & pastries",
    "Fertiggericht": "Ready meal", "Selbst gekocht": "Home-cooked", "Glace": "Ice cream", "Kräuter": "Herbs",
    "Konserven": "Tinned food", "Teigwaren & Reis": "Pasta & rice", "Backzutaten": "Baking ingredients",
    "Saucen & Öle": "Sauces & oils", "Müesli & Frühstück": "Cereal & breakfast", "Snacks & Süsses": "Snacks & sweets",
    "Getränke": "Drinks", "Notvorrat": "Emergency supplies",
    "Rotwein": "Red wine", "Weisswein": "White wine", "Schaumwein": "Sparkling wine", "Dessertwein": "Dessert wine",
    "Likörwein": "Fortified wine", "Obstbrand": "Fruit brandy", "Likör": "Liqueur", "Bitter & Aperitif": "Bitters & aperitif",
    "Ungeöffnet": "Unopened", "Fast voll": "Almost full", "Halb voll": "Half full", "Fast leer": "Almost empty",
    "Weizen": "Wheat beer", "Sauerbier": "Sour beer", "Belgisch": "Belgian", "Alkoholfrei": "Alcohol-free",
    "Kaffeebohnen": "Coffee beans", "Kaffee gemahlen": "Ground coffee", "Kapseln": "Capsules", "Schwarztee": "Black tea",
    "Grüntee": "Green tea", "Kräutertee": "Herbal tea", "Früchtetee": "Fruit tea", "Hell": "Light", "Dunkel": "Dark",
    "Ganz": "Whole", "Gemahlen": "Ground", "Gerebelt": "Crushed", "Mischung": "Blend", "Scharf": "Hot",
    "Sehr scharf": "Very hot",
    "Dokumentation": "Documentary", "Konzert": "Concert", "Hörbuch": "Audiobook", "Box-Set": "Box set",
    "Ungelesen": "Unread", "Am Lesen": "Reading", "Abgebrochen": "Abandoned", "Taschenbuch": "Paperback",
    "E-Book": "E-book", "Graphic Novel": "Graphic novel", "Sammelband": "Omnibus",
    "Versiegelt": "Sealed", "Aufgebaut": "Built", "Zerlegt": "Taken apart", "Im Bau": "In progress",
    "Ungespielt": "Not played", "Am Spielen": "Playing", "Durchgespielt": "Completed", "100 %": "100%",
    "Modul": "Cartridge", "Komplett mit Hülle": "Complete with case", "Ohne Anleitung": "Without manual",
    "Nur Datenträger": "Disc or cartridge only", "Einfach": "Easy", "Anspruchsvoll": "Demanding",
    "Expertenspiel": "Expert game", "Neu": "New", "Angefangen": "Started", "Fertig": "Finished",
    "Aufgehängt": "On the wall", "Leicht": "Easy", "Schwer": "Hard",
    "Silber": "Silver", "Platin": "Platinum", "Kupfer": "Copper", "Bimetall": "Bimetallic",
    "Polierte Platte (PP)": "Proof (PF)", "Stempelglanz (st)": "Uncirculated (UNC)",
    "Vorzüglich (vz)": "Extremely fine (EF)", "Sehr schön (ss)": "Very fine (VF)", "Schön (s)": "Fine (F)",
    "Gut erhalten (ge)": "Good (G)", "Postfrisch": "Mint, never hinged", "Ungebraucht mit Falz": "Mint, hinged",
    "Gestempelt": "Used", "Auf Brief": "On cover",
    "Armbanduhr": "Wristwatch", "Taschenuhr": "Pocket watch", "Kette": "Necklace", "Armband": "Bracelet",
    "Ohrringe": "Earrings", "Automatik": "Automatic", "Handaufzug": "Manual winding",
    "Schmerzen & Fieber": "Pain & fever", "Erkältung": "Cold & flu", "Magen & Darm": "Stomach & bowel",
    "Allergie": "Allergy", "Haut & Wunden": "Skin & wounds", "Augen & Ohren": "Eyes & ears", "Verband": "Dressings",
    "Rezeptpflichtig": "Prescription only", "Tabletten": "Tablets", "Sirup": "Syrup", "Salbe": "Ointment",
    "Tropfen": "Drops", "Zäpfchen": "Suppositories",
    "Haushalt": "Household", "Küche": "Kitchen", "Unterhaltung": "Entertainment", "Smart Home": "Smart home",
    "Garten": "Garden", "Handwerkzeug": "Hand tools", "Elektrowerkzeug": "Power tools",
    "Messwerkzeug": "Measuring tools", "Gartenwerkzeug": "Garden tools", "Zubehör": "Accessories",
    "Verbrauchsmaterial": "Consumables",
    "Sonnig": "Sunny", "Hell, indirekt": "Bright, indirect", "Halbschatten": "Partial shade", "Schatten": "Shade",
    "Mehrmals pro Woche": "Several times a week", "Wöchentlich": "Weekly", "Alle 2 Wochen": "Every 2 weeks",
    "Monatlich": "Monthly",
    "Oberteil": "Top", "Hose": "Trousers", "Kleid & Jupe": "Dress & skirt", "Jacke": "Jacket", "Schuhe": "Shoes",
    "Accessoire": "Accessory", "Ganzjährig": "All year", "Sommer": "Summer", "Übergang": "Between seasons",
    "Parfum": "Perfume", "Hautpflege": "Skin care", "Haarpflege": "Hair care", "Sonnenschutz": "Sun protection",
    "Papier": "Paper", "Karte": "Card", "Frühling": "Spring", "Herbst": "Autumn", "Weihnachten": "Christmas",
    "Selten": "Rarely", "Behalten": "Keep", "Verkaufen": "Sell", "Verschenken": "Give away", "Entsorgen": "Dispose of",
    "Offen": "Undecided",
    # Units of fields
    "von 5": "of 5", "Jahre": "years", "% Vol.": "% ABV", "Min.": "min", "Std.": "h", "U/min": "rpm",
}

# The same German word means something else in these templates.
IN_TEMPLATE = {
    ("spirits", "Inhalt"): "Volume", ("beer", "Inhalt"): "Volume", ("perfume", "Inhalt"): "Volume",
    ("comics", "Text"): "Writer", ("stamps", "Motiv"): "Theme", ("vouchers", "Form"): "Format",
}

ITEM_UNITS = {
    ("Packung", "Packungen"): ("pack", "packs"), ("Stück", "Stück"): ("piece", "pieces"),
    ("Flasche", "Flaschen"): ("bottle", "bottles"), ("Glas", "Gläser"): ("jar", "jars"),
    ("Exemplar", "Exemplare"): ("copy", "copies"), ("CD", "CDs"): ("CD", "CDs"),
    ("Platte", "Platten"): ("record", "records"), ("Heft", "Hefte"): ("issue", "issues"),
    ("Set", "Sets"): ("set", "sets"), ("Spiel", "Spiele"): ("game", "games"),
    ("Puzzle", "Puzzles"): ("puzzle", "puzzles"), ("Karte", "Karten"): ("card", "cards"),
    ("Münze", "Münzen"): ("coin", "coins"), ("Marke", "Marken"): ("stamp", "stamps"),
    ("Modell", "Modelle"): ("model", "models"), ("Gerät", "Geräte"): ("device", "devices"),
    ("Rolle", "Rollen"): ("spool", "spools"), ("Pflanze", "Pflanzen"): ("plant", "plants"),
    ("Kiste", "Kisten"): ("box", "boxes"),
}

# Names and terms that are written the same way in English.
SAME = set("""CDs|LEGO|Puzzles|Name|Region|Format|Form|Genre|Edition|Label|Status|Medium|Material|ISBN|Text|Link|Link (Brickset, BrickLink …)
Set / Edition|Holo / Foil|Tannin|Rosé|Whisky|Gin|Rum|Vodka|Tequila & Mezcal|Cognac & Brandy|Lager|Pils|IPA|Pale Ale
Stout & Porter|Amber|Mild|Paste|DVD|Blu-ray|4K UHD|Blu-ray 3D|VHS|Digital|Film|Album|Single|EP|Compilation|Live
Soundtrack|LP 12"|Maxi 12"|EP 10"|Single 7"|33⅓|45|78|Hardcover|Comic|Manga|City|Technic|Star Wars|Creator / Expert
Icons|Ideas|Harry Potter|Marvel / DC|Ninjago|Friends|Architecture|Speed Champions|Duplo|Classic|PlayStation 5
PlayStation 4|Xbox Series|Xbox One|Nintendo Switch 2|Nintendo Switch|PC|Retro|Disc|Pokémon|Magic|Yu-Gi-Oh!|One Piece
Lorcana|Panini|Sport|Mint|Near Mint|Excellent|Good|Light Played|Played|Poor|PSA|BGS|CGC|Gold|Nickel|1:12|1:18|1:24
1:43|1:64|1:87 (H0)|1:160 (N)|Ring|Quarz|Solar|Smart|Spray|Computer|PLA|PLA+|PETG|ABS|ASA|TPU|Nylon|Resin|1.75|2.85
Winter|Make-up|Mint (M)|Near Mint (NM)|Very Good Plus (VG+)|Very Good (VG)|Good (G)|Poor (P)|0|6|12|16|18
g|l|%|cl|IBU|‰|mm|°C|cm|ml""".replace("\n", "|").split("|")) - {"Quarz"}
CATALOG["Quarz"] = "Quartz"

PROMPTS = {prompts.WINE_SCAN: prompts.WINE_SCAN_EN, prompts.WINE_CHAT: prompts.WINE_CHAT_EN,
           prompts.DEFAULT_CHAT: prompts.DEFAULT_CHAT_EN}

EN = {**CATALOG, **FIELD_TYPE_NAMES, **MESSAGES, **PROMPTS}


def translate_template(template, lang):
    """A copy of a template in the language. `names` holds its name in all languages."""
    out = copy.deepcopy(template)
    out["names"] = [template["name"], tr(template["name"], "en")]
    if lang == "de":
        return out

    def t(text):
        return IN_TEMPLATE.get((template["id"], text)) or tr(text, lang)
    for key in ("group", "name", "name_label", "description", "scan_prompt", "chat_prompt"):
        out[key] = t(out[key])
    out["unit_one"], out["unit_many"] = ITEM_UNITS[out["unit_one"], out["unit_many"]]
    for field in out["fields"]:
        field["label"], field["unit"] = t(field["label"]), t(field["unit"])
        field["options"] = [t(o) for o in field["options"]]
    out["scan_prompt"] = scan_text(out["id"], out["name_label"], out["fields"], lang) or out["scan_prompt"]
    return out
