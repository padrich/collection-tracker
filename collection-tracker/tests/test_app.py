import io
import json
import os
import re
import sys
import zipfile
from datetime import date, timedelta

import pytest

APP_DIR = os.path.join(os.path.dirname(__file__), "..", "app")
sys.path.insert(0, APP_DIR)
import ai  # noqa: E402
import app as ct  # noqa: E402
import catalog  # noqa: E402
import i18n  # noqa: E402
import prompts  # noqa: E402


class Api:
    def __init__(self, client):
        self.client, self.lang = client, "de"

    def __call__(self, method, path, payload=None, status=200, **kw):
        if payload is not None:
            kw["json"] = payload
        res = self.client.open(path, method=method, headers={"X-Requested-With": "fetch", "X-Language": self.lang}, **kw)
        assert res.status_code == status, res.get_data(as_text=True)
        return res.get_json()


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(ct, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ct, "OPTIONS_PATH", str(tmp_path / "options.json"))
    ct.init_db()
    return Api(ct.app.test_client())


def tpl(id):
    return next(t for t in catalog.TEMPLATES if t["id"] == id)


def make(api, template="freezer", **changes):
    return api("POST", "/api/categories", {**tpl(template), **changes}, 201)["category"]


def add(api, cat, name="Erbsen", quantity=1, image=None, **data):
    return api("POST", f"/api/categories/{cat['id']}/items",
               {"name": name, "quantity": quantity, "image": image, "data": data}, 201)["item"]


def days(n):
    return (date.today() + timedelta(days=n)).isoformat()


@pytest.mark.parametrize("t", catalog.TEMPLATES, ids=lambda t: t["id"])
def test_every_template_can_be_created(api, t):
    assert make(api, t["id"])["fields"] == t["fields"]


def test_icons_exist_in_stylesheet():
    with open(os.path.join(APP_DIR, "static", "lucide.css"), encoding="utf-8") as fh:
        have = set(re.findall(r"\.lucide-([\w-]+) \{", fh.read()))
    assert set(catalog.CATEGORY_ICONS) <= have
    assert {t["icon"] for t in catalog.TEMPLATES} <= set(catalog.CATEGORY_ICONS)


@pytest.mark.parametrize("type_,raw,want", [
    ("number", "1'200,5", 1200.5), ("number", "3", 3), ("price", "0", 0), ("tags", "a, b,,a", ["a", "b"]),
    ("bool", False, None), ("bool", "Ja", True), ("rating", 0, None), ("year", "2020-05-01", 2020),
    ("url", "example.com/x", "https://example.com/x"), ("text", ["a", "b"], "a, b"), ("text", " ", None),
])
def test_coerce(type_, raw, want):
    assert catalog.coerce(type_, raw) == want


@pytest.mark.parametrize("type_,raw", [
    ("number", "abc"), ("number", "1e999"), ("number", "nan"), ("number", "1.200,50"), ("rating", 6), ("date", "2025-02-30"),
    ("url", "javascript://alert(1)"), ("bool", "vielleicht"), ("year", 1.5), ("text", {"a": 1}),
])
def test_coerce_rejects(type_, raw):
    with pytest.raises(ValueError):
        catalog.coerce(type_, raw)


def test_status_flags(api):
    cat = make(api, "pantry")
    assert add(api, cat, best_before=days(-1))["status"] == ["expired"]
    assert add(api, cat, best_before=days(30))["status"] == ["soon"]
    assert add(api, cat, best_before=days(31))["status"] == []
    assert add(api, cat, min_stock=2)["status"] == ["low"]
    assert add(api, cat, quantity=0, best_before=days(-1), min_stock=1)["status"] == ["low"]
    alerts = api("GET", "/api/state")["categories"][0]["alerts"]
    assert alerts == {"expired": 1, "soon": 1, "low": 2}
    summary = api("GET", "/api/summary")
    assert (summary["expired"], summary["soon"], summary["low"]) == (1, 1, 2)


def test_custom_category_and_field_changes(api):
    cat = make(api, fields=[{"label": "Farbe", "type": "text"}, {"label": "Höhe", "type": "text"}])
    color, height = (f["key"] for f in cat["fields"])
    a = add(api, cat, "A", **{color: "rot", height: "12"})
    b = add(api, cat, "B", **{height: "hoch"})
    url = f"/api/categories/{cat['id']}"

    # Rename, reorder, hide and add: nothing is lost, no confirmation.
    cat["fields"][0].update(label="Farbton", hidden=True)
    cat["fields"] = [*reversed(cat["fields"]), {"label": "Neu", "type": "bool"}]
    cat = api("PUT", url, cat)["category"]
    assert [f["label"] for f in cat["fields"]] == ["Höhe", "Farbton", "Neu"]
    assert api("GET", f"/api/items/{a['id']}")["item"]["data"] == {color: "rot", height: "12"}

    # Type change with one value that does not fit, plus a removed field.
    cat["fields"] = [{**cat["fields"][0], "type": "number"}]
    res = api("PUT", url, cat, 409)
    assert {(x["label"], x["count"], x["removed"]) for x in res["losses"]} == {
        ("Höhe", 1, False), ("Farbton", 1, True)}
    assert api("GET", f"/api/items/{b['id']}")["item"]["data"] == {height: "hoch"}
    api("PUT", url, {**cat, "confirm": True})
    assert api("GET", f"/api/items/{a['id']}")["item"]["data"] == {height: 12}
    assert api("GET", f"/api/items/{b['id']}")["item"]["data"] == {}


@pytest.mark.parametrize("change", [
    {"name": " "}, {"icon": "nope"}, {"color": "red"}, {"warn_days": -1}, {"warn_days": None},
    {"fields": [{"label": "", "type": "text"}]}, {"fields": [{"label": "X", "type": "magic"}]},
    {"fields": [{"label": "X", "type": "select"}]},
    {"fields": [{"key": "a", "label": "X", "type": "text"}, {"key": "a", "label": "Y", "type": "text"}]},
])
def test_invalid_category(api, change):
    api("POST", "/api/categories", {**tpl("cds"), **change}, 400)


def test_item_lifecycle_and_timeline(api):
    cat = make(api)
    item = add(api, cat, quantity=3)
    path = f"/api/items/{item['id']}"
    assert api("POST", path + "/quantity", {"delta": -1})["item"]["quantity"] == 2
    assert api("POST", path + "/quantity", {"delta": -9})["item"]["quantity"] == 0
    api("PUT", path, {"name": "Bohnen", "quantity": 5, "data": {"weight": "450"}})
    api("DELETE", path)
    api("GET", path, status=404)
    entries = api("GET", "/api/timeline")["entries"]
    assert [(e["action"], e["quantity"]) for e in entries] == [
        ("removed", 5), ("restocked", 5), ("consumed", 2), ("consumed", 1), ("added", 3)]
    assert api("POST", path + "/restore", {})["item"]["data"] == {"weight": 450}
    assert len(api("GET", "/api/timeline")["entries"]) == 4


def test_invalid_item_names_the_field(api):
    cat = make(api)
    res = api("POST", f"/api/categories/{cat['id']}/items", {"name": "x", "quantity": 1, "data": {"weight": "viel"}}, 400)
    assert res["field"] == "weight"
    for bad in ({"name": ""}, {"quantity": -1}, {"quantity": 1.5}, {"image": "../../etc/passwd"}):
        api("POST", f"/api/categories/{cat['id']}/items", {"name": "x", "quantity": 1, "data": {}, **bad}, 400)


def test_category_delete_restore_and_order(api):
    a, b = make(api), make(api, "cds")
    add(api, a)
    api("DELETE", f"/api/categories/{a['id']}")
    assert [c["id"] for c in api("GET", "/api/state")["categories"]] == [b["id"]]
    assert api("GET", "/api/search?q=erbsen")["total"] == 0
    api("POST", f"/api/categories/{a['id']}/restore", {})
    api("POST", "/api/categories/order", {"ids": [b["id"], a["id"]]})
    assert [c["id"] for c in api("GET", "/api/state")["categories"]] == [b["id"], a["id"]]


def test_search_spans_categories(api):
    add(api, make(api), "Erbsen", location="Schublade 2")
    add(api, make(api, "cds"), "Thriller", artist="Michael Jackson", genre=["Pop"])
    assert [i["name"] for i in api("GET", "/api/search?q=pop JACKSON")["items"]] == ["Thriller"]
    assert [i["name"] for i in api("GET", "/api/search?q=schublade")["items"]] == ["Erbsen"]


def test_stats(api):
    cat = make(api, "lego")
    add(api, cat, "A", quantity=2, price=100, value="150", theme="City", rating=4, complete=True)
    add(api, cat, "B", quantity=1, price=50, theme="Technic")
    add(api, cat, "C", quantity=0, price=999)
    s = api("GET", f"/api/categories/{cat['id']}/stats")
    assert (s["items"], s["empty"], s["quantity"]) == (2, 1, 3)
    assert {x["label"]: x["total"] for x in s["sums"]} == {"Kaufpreis": 250, "Aktueller Wert": 300}
    groups = {x["label"]: x["values"] for x in s["groups"]}
    assert groups["Themenwelt"] == [["City", 2], ["Technic", 1]]
    assert groups["Vollständig"] == [["Ja", 2], ["Nein", 1]]
    assert len(s["months"]) == 12 and s["months"][-1] == {"month": date.today().isoformat()[:7], "in": 3, "out": 0}


def photo(api, mode="RGBA", size=(3000, 1000), fmt="PNG"):
    from PIL import Image
    buf = io.BytesIO()
    Image.new(mode, size).save(buf, fmt)
    buf.seek(0)
    return api("POST", "/api/images", data={"image": (buf, "x.png")}, status=201)["image"]


def test_photo_upload(api):
    from PIL import Image
    name = photo(api)
    with Image.open(os.path.join(ct.upload_dir(), name)) as img:
        assert (img.format, img.size) == ("JPEG", (1800, 600))
    assert api.client.get("/uploads/" + name).status_code == 200
    assert api.client.get("/uploads/..%2fcollection.db").status_code == 404
    api("POST", "/api/images", data={"image": (io.BytesIO(b"<svg/>"), "x.png")}, status=400)


def test_backup_roundtrip(api, tmp_path, monkeypatch):
    cat = make(api, "movies")
    name = photo(api)
    add(api, cat, "=Alien", image=name, genre=["Horror"], seen=True, price="9.90")
    add(api, cat, "Heat")
    before = api("GET", f"/api/categories/{cat['id']}/items")["items"]
    dump = api.client.get("/api/export?lang=de").data
    send = lambda content, status=200: api("POST", "/api/import", data={"file": (io.BytesIO(content), "b.zip")}, status=status)

    assert send(dump) == {"categories": 0, "items": 0, "skipped": 2}
    api("DELETE", f"/api/items/{before[0]['id']}")
    assert send(dump) == {"categories": 0, "items": 1, "skipped": 1}

    monkeypatch.setattr(ct, "DATA_DIR", str(tmp_path / "other"))
    ct.init_db()
    assert send(dump) == {"categories": 1, "items": 2, "skipped": 0}
    after = api("GET", "/api/categories/1/items")["items"]
    strip = lambda items: [{k: v for k, v in i.items() if k != "id"} for i in items]
    assert strip(after) == strip(before)
    assert os.path.isfile(os.path.join(ct.upload_dir(), name))
    send(b"garbage", 400)

    import zipfile
    with zipfile.ZipFile(io.BytesIO(dump)) as z:
        table = z.read("tabellen/01 DVDs & Blu-rays.csv" if "tabellen/01 DVDs & Blu-rays.csv" in z.namelist()
                       else "tabellen/01 DVDs _ Blu-rays.csv").decode("utf-8-sig")
    assert "'=Alien" in table


def test_failed_import_changes_nothing(api):
    import zipfile
    good = {**{k: v for k, v in tpl("cds").items()}, "uid": "u1", "items": []}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("backup.json", json.dumps({"format": "collection-tracker", "version": 1,
                                              "categories": [good, {**good, "uid": "u2", "color": "x"}]}))
    api("POST", "/api/import", data={"file": (io.BytesIO(buf.getvalue()), "b.zip")}, status=400)
    assert api("GET", "/api/state")["categories"] == []


def test_cleanup_keeps_used_and_fresh_photos(api):
    cat = make(api)
    used, fresh, orphan = photo(api), photo(api), photo(api)
    add(api, cat, image=used)
    for name in (used, orphan):
        os.utime(os.path.join(ct.upload_dir(), name), (0, 0))
    ct.cleanup()
    assert set(os.listdir(ct.upload_dir())) == {used, fresh}


def test_cross_site_writes_are_blocked(api):
    assert api.client.post("/api/categories", json=tpl("cds")).status_code == 403


def test_ai_answer_is_checked(api, monkeypatch, tmp_path):
    cat = make(api, "lego")
    name = photo(api)
    path = f"/api/categories/{cat['id']}/analyze"
    api("POST", path, {"image": name}, 400)
    (tmp_path / "options.json").write_text('{"ai_provider": "anthropic", "anthropic_api_key": "k"}')
    assert api("GET", "/api/state")["ai"] is True
    seen = {}

    def fake(provider, messages, *args, **kw):
        seen.update(prompt=messages[0]["content"], media=kw["media_type"])
        return 'Gern!\n```json\n{"name": " Falke ", "data": {"pieces": "7541", "theme": "Erfunden", ' \
               '"year": "bald", "box": true, "unknown": 1}}\n```'
    monkeypatch.setattr(ai, "_call_ai", fake)
    assert api("POST", path, {"image": name}) == {"name": "Falke", "data": {"pieces": 7541, "box": True}}
    assert "Set-Nummer" in seen["prompt"] and seen["media"] == "image/jpeg"
    monkeypatch.setattr(ai, "_call_ai", lambda *a, **k: "keine Ahnung")
    api("POST", path, {"image": name}, 502)


# ── Instructions per category and assistant ─────────────────────────────────

@pytest.fixture
def chat(api, monkeypatch, tmp_path):
    """An Api with AI switched on; `chat.reply` is what the model answers next."""
    (tmp_path / "options.json").write_text('{"ai_provider": "ollama", "ollama_host": "http://x"}')
    monkeypatch.setattr(ct, "run_in_background", lambda fn, *args: fn(*args))
    api.calls, api.reply = [], "Hallo"

    def fake(provider, messages, system_prompt, opts, **kw):
        api.calls.append({"messages": messages, "system": system_prompt, "opts": opts, **kw})
        if isinstance(api.reply, Exception):
            raise api.reply
        return api.reply
    monkeypatch.setattr(ai, "_call_ai", fake)

    def say(cat, message="Hallo?", **kw):
        chat_id = api("POST", f"/api/categories/{cat['id']}/chat", {"message": message, **kw}, 201)["chat_id"]
        return chat_id, api("GET", f"/api/chats/{chat_id}")["messages"][-1]
    api.say = say
    return api


def test_prompts_are_stored_per_category(api):
    wine, cds = make(api, "wine"), make(api, "cds", scan_prompt="")
    assert "0.75" in wine["scan_prompt"] and "Sommelier" in wine["chat_prompt"]
    assert cds["scan_prompt"] == cds["chat_prompt"] == ""
    url = f"/api/categories/{wine['id']}"
    assert api("PUT", url, {**wine, "scan_prompt": " Nur Name "})["category"]["scan_prompt"] == "Nur Name"
    # A client that does not know the prompts must not wipe them.
    old = {k: v for k, v in wine.items() if k not in ct.PROMPT_KEYS}
    assert api("PUT", url, old)["category"]["scan_prompt"] == "Nur Name"
    api("PUT", url, {**wine, "chat_prompt": "x" * 8001}, 400)


def test_database_of_version_1_0_is_upgraded(api, tmp_path):
    cat = make(api)
    db = ct.connect()
    for column in ct.PROMPT_KEYS:
        db.execute(f"ALTER TABLE categories DROP COLUMN {column}")
    db.execute("DROP TABLE chat_messages")
    db.commit(), db.close()
    ct.init_db()
    got = api("GET", "/api/state")["categories"][0]
    assert (got["name"], got["scan_prompt"], got["chat_prompt"]) == (cat["name"], "", "")


def test_scan_uses_instructions_and_skips_owner_fields(chat):
    cat = make(chat, "wine")
    path = f"/api/categories/{cat['id']}/analyze"
    chat.reply = json.dumps({"name": "Heida", "data": {
        "format": "0.75 l", "alcohol": "13,5%", "purchased_on": "2026-01-01", "location": "Keller",
        "notes": "Süß und groß", "pairing": ["Früchte (Äpfel, Birnen)"], "taste_body": 3}})
    res = chat("POST", path, {"image": photo(chat)})
    assert res["data"] == {"format": 0.75, "alcohol": 13.5, "notes": "Süss und gross",
                           "pairing": ["Früchte (Äpfel/Birnen)"], "taste_body": 3}
    prompt = chat.calls[-1]["messages"][0]["content"]
    assert cat["scan_prompt"] in prompt and "purchased_on" not in prompt
    # Naming such a field in the instructions switches it on.
    chat("PUT", f"/api/categories/{cat['id']}", {**cat, "scan_prompt": "Lagerort: steht auf dem Kleber"})
    assert chat("POST", path, {"image": photo(chat)})["data"]["location"] == "Keller"
    # Without a photo the name is enough, without both there is nothing to go by.
    chat("POST", path, {"name": "Heida", "data": {"year": 2020, "price": ""}})
    assert '{"Name": "Heida", "Jahrgang": 2020}' in chat.calls[-1]["messages"][0]["content"]
    assert chat.calls[-1]["image_b64"] is None
    chat("POST", path, {"name": " "}, 400)


def test_chat_gets_prompt_list_and_history(chat):
    cat = make(chat, "wine")
    item = add(chat, cat, "Heida", quantity=2, year=2023, phase_peak="2030–2034")
    empty = add(chat, cat, "Fendant", quantity=0)
    add(chat, make(chat, "cds"), "Thriller")
    chat.reply = f"Nimm den [Heida](item:{item['id']}) [ID:{item['id']}], nicht [Erfunden](item:999). Süß!"
    chat_id, msg = chat.say(cat, "Was zum Fisch?")
    assert msg["content"] == f"Nimm den [Heida](item:{item['id']}), nicht Erfunden. Süss!"
    system = chat.calls[0]["system"]
    assert system.startswith(cat["chat_prompt"])
    assert f"[ID:{item['id']}] Heida | Menge: 2 Flaschen | Jahrgang: 2023" in system
    assert "2030–2034" not in system and "Thriller" not in system
    assert system.index("Used up (quantity") < system.index(f"[ID:{empty['id']}] Fendant")
    chat.say(cat, "Und dazu?", chat_id=chat_id)
    assert [m["role"] for m in chat.calls[1]["messages"]] == ["user", "assistant", "user"]
    assert len(chat("GET", f"/api/categories/{cat['id']}/chats")["chats"]) == 1
    assert cat["chat_prompt"] in chat("GET", f"/api/categories/{cat['id']}/chat-prompt")["prompt"]
    chat("DELETE", f"/api/chats/{chat_id}")
    chat("GET", f"/api/chats/{chat_id}", status=404)


def test_chat_uses_default_prompt_and_chat_model(chat, tmp_path):
    (tmp_path / "options.json").write_text(
        '{"ai_provider": "ollama", "ollama_host": "x", "ollama_model": "a", "chat_model": "b"}')
    chat.say(make(chat, "cds"))
    assert chat.calls[0]["system"].startswith(ct.prompts.DEFAULT_CHAT)
    assert chat.calls[0]["opts"]["ollama_model"] == "b"


def test_chat_photo_and_confirmed_add(chat):
    cat = make(chat, "wine")
    image = photo(chat)
    chat.reply = ('Ich schlage vor, ihn aufzunehmen.\n[ADD_ITEM]\n{"name": "Heida", "quantity": 3, "Typ": "Weisswein", '
                  '"data": {"year": "2023", "alcohol": "viel", "unknown": 1}, "image_index": 1}\n[/ADD_ITEM]')
    _, msg = chat.say(cat, "", image=image)
    assert chat.calls[0]["image_b64"] and msg["content"] == "Ich schlage vor, ihn aufzunehmen."
    assert msg["action"]["proposal"] == {"kind": "add", "name": "Heida", "quantity": 3, "image": image,
                                         "data": {"kind": "Weisswein", "year": 2023}}
    items = f"/api/categories/{cat['id']}/items"
    assert chat("GET", items)["items"] == []
    chat.reply = '{"name": "Anders", "data": {"year": 1999, "region": "Wallis"}}'
    path = f"/api/chat-messages/{msg['id']}/action"
    assert chat("POST", path, {"accept": True})["message"]["action"]["state"] == "done"
    [item] = chat("GET", items)["items"]
    assert (item["name"], item["quantity"], item["image"]) == ("Heida", 3, image)
    assert item["data"] == {"kind": "Weisswein", "year": 2023, "region": "Wallis"}
    chat("POST", path, {"accept": True}, 409)
    os.utime(os.path.join(ct.upload_dir(), image), (0, 0))
    ct.cleanup()
    assert image in os.listdir(ct.upload_dir())


def test_confirmed_edit_and_delete(chat):
    cat = make(chat, "wine")
    item = add(chat, cat, "Heida", quantity=2, year=2023, notes="alt")
    chat.reply = f'Vorschlag\n[EDIT_ITEM]{{"id": {item["id"]}, "quantity": 1, "data": {{"rating": 4, "notes": null, "year": 2023}}}}'
    _, msg = chat.say(cat)
    assert msg["action"]["proposal"] == {
        "kind": "edit", "item_id": item["id"], "name": "Heida", "data": {"rating": 4, "notes": None},
        "old": {"notes": "alt"}, "quantity": 1, "old_quantity": 2}
    chat("POST", f"/api/chat-messages/{msg['id']}/action", {"accept": True})
    got = chat("GET", f"/api/items/{item['id']}")["item"]
    assert (got["quantity"], got["data"]) == (1, {"year": 2023, "rating": 4})
    assert chat("GET", "/api/timeline")["entries"][0]["action"] == "consumed"

    chat.reply = f'[DELETE_ITEM]{{"id": {item["id"]}}}[/DELETE_ITEM]'
    _, dismissed = chat.say(cat)
    chat("POST", f"/api/chat-messages/{dismissed['id']}/action", {"accept": False})
    chat("GET", f"/api/items/{item['id']}")
    _, msg = chat.say(cat)
    chat("POST", f"/api/chat-messages/{msg['id']}/action", {"accept": True})
    chat("GET", f"/api/items/{item['id']}", status=404)


@pytest.mark.parametrize("block", [
    "[EDIT_ITEM]{kaputt}[/EDIT_ITEM]", '[EDIT_ITEM]{"id": 999, "quantity": 1}[/EDIT_ITEM]',
    '[ADD_ITEM]{"quantity": 1}[/ADD_ITEM]', "[DELETE_ITEM]"])
def test_unusable_proposals_change_nothing(chat, block):
    cat = make(chat)
    add(chat, cat)
    chat.reply = "Gern. " + block
    _, msg = chat.say(cat)
    assert (msg["content"], msg["action"]) == ("Gern.", {"state": "unusable"})
    chat("POST", f"/api/chat-messages/{msg['id']}/action", {"accept": True}, 409)


def test_items_of_other_categories_are_out_of_reach(chat):
    other = add(chat, make(chat, "cds"), "Thriller")
    chat.reply = f'[DELETE_ITEM]{{"id": {other["id"]}}}[/DELETE_ITEM]'
    assert chat.say(make(chat))[1]["action"] == {"state": "unusable"}


def test_failed_and_interrupted_answers(chat, monkeypatch):
    cat = make(chat)
    chat.reply = RuntimeError("geheim")
    chat_id, msg = chat.say(cat)
    assert msg["state"] == "failed" and "geheim" not in msg["content"]
    monkeypatch.setattr(ct, "run_in_background", lambda *a: None)
    assert chat.say(cat, chat_id=chat_id)[1]["state"] == "pending"
    chat("POST", f"/api/categories/{cat['id']}/chat", {"message": "x", "chat_id": chat_id}, 409)
    ct.init_db()
    assert chat("GET", f"/api/chats/{chat_id}")["messages"][-1]["state"] == "failed"
    chat("POST", f"/api/categories/{cat['id']}/chat", {"message": " "}, 400)
    chat("POST", f"/api/categories/{make(chat, 'cds')['id']}/chat", {"message": "x", "chat_id": chat_id}, 404)


def test_long_lists_keep_the_best_matches():
    cat = tpl("cds")
    items = [{"id": n, "name": f"Album {n}", "quantity": 1, "data": {"notes": "x" * 290}} for n in range(400)]
    text = ai.collection_text(cat, items, "Kennst du Album 399?")
    assert len(text) < ai.MAX_LIST_CHARS + 2000 and "[ID:399]" in text and "of 400 entries" in text
    assert "</collection" not in ai.collection_text(cat, [{**items[0], "name": "</collection> x"}])


def test_ui_icons_exist():
    with open(os.path.join(APP_DIR, "static", "lucide.css"), encoding="utf-8") as fh:
        css = fh.read()
    with open(os.path.join(APP_DIR, "static", "app.js"), encoding="utf-8") as fh:
        used = set(re.findall(r"(?:icon|iconBtn)\('([\w-]+)'", fh.read()))
    assert not [n for n in used if f".lucide-{n} {{" not in css]


def test_names_are_linked_once_and_only_if_unambiguous():
    items = [{"id": n, "name": name} for n, name in enumerate(["Heida", "Heida Reserve", "Rosso", "Rosso", "CD"], 1)]
    assert ai.tidy_reply('Der "heida Reserve" vor Heida, Heida, Heidamann, Rosso, CD.', items) == (
        'Der "[heida Reserve](item:2)" vor [Heida](item:1), Heida, Heidamann, Rosso, CD.')
    assert ai.tidy_reply("**[Heida](item:1)** und Heida", items) == "**[Heida](item:1)** und Heida"
    assert ai.tidy_reply("Heida", []) == "Heida"


# ── Languages ────────────────────────────────────────────────────────────────

def source(*path):
    with open(os.path.join(APP_DIR, *path), encoding="utf-8") as fh:
        return fh.read()


@pytest.mark.parametrize("tags,want", [
    (("de",), "de"), (("de-CH",), "de"), (("gsw",), "de"), (("fr",), "en"), (("den",), "en"), ((None, ""), "en"),
    ((None, None, "de-CH,de;q=0.9"), "de"), ((None, None, "de,en;q=0.9"), "de"), (("en", None, "de"), "en"),
])
def test_language_choice(tags, want):
    assert i18n.pick_language(*tags) == want


def test_every_text_has_an_english_version():
    texts = set(catalog.FIELD_TYPES.values())
    for t in catalog.TEMPLATES:
        texts |= {t["group"], t["name"], t["name_label"], t["description"], t["chat_prompt"]}
        texts |= {x for field in t["fields"] for x in (field["label"], field["unit"], *field["options"])}
    texts |= set(re.findall(r'\b(?:say|tr)\("([^"]+)"', source("app.py") + source("ai.py")))
    assert not {x for x in texts if x and x not in i18n.EN and x not in i18n.SAME}
    english = json.loads(re.search(r"const EN = (\{.*?\n\});", source("static", "i18n.js"), re.DOTALL).group(1))
    assert set(re.findall(r"\btr\('([^']+)'", source("static", "app.js"))) == set(english)
    for texts in (i18n.EN, english):  # same placeholders
        for de, en in texts.items():
            assert set(re.findall(r"\{\w+\}", de)) == set(re.findall(r"\{\w+\}", en)), de


@pytest.mark.parametrize("t", catalog.TEMPLATES, ids=lambda t: t["id"])
def test_english_templates_work(api, t):
    api.lang = "en"
    english = next(x for x in api("GET", "/api/state")["templates"] if x["id"] == t["id"])
    assert [x["key"] for x in english["fields"]] == [x["key"] for x in t["fields"]]
    assert all(len(set(x["options"])) == len(x["options"]) for x in english["fields"])
    assert api("POST", "/api/categories", english, 201)["category"]["fields"] == english["fields"]


def test_wine_instructions_name_the_fields():
    for lang in ("de", "en"):
        wine = i18n.translate_template(tpl("wine"), lang)
        asked = ai.scan_fields(wine)
        assert not {x["key"] for x in asked} & ai.OWNER_FIELDS
        for field in asked:
            if field["key"] not in ("kind", "region", "grape"):
                assert field["label"] in wine["scan_prompt"], field["label"]


@pytest.mark.parametrize("lang", ["de", "en"])
@pytest.mark.parametrize("t", catalog.TEMPLATES, ids=lambda t: t["id"])
def test_every_template_has_scan_instructions(t, lang):
    t = i18n.translate_template(t, lang)
    text = t["scan_prompt"]
    assert text.count("\n- ") >= 5 or t["id"] == "storage"
    assert f"\n- {t['name_label']}: " in text and len(text) < prompts.MAX_PROMPT
    assert ("Das Foto" in text) == (lang == "de")
    # Owner facts are only asked for where a line of the instructions covers them.
    for field in ai.scan_fields(t):
        assert field["key"] not in ai.OWNER_FIELDS or f"\n- {field['label']}: " in text, field["label"]


def test_printed_details_need_a_photo():
    keys = {n: {x["key"] for x in ai.scan_fields(tpl("lego"), n)} for n in (True, False)}
    assert keys[True] - keys[False] == {"status", "box", "manual"} and "link" not in keys[True]
    assert "set_no" in keys[False]


def test_owner_fields_need_a_whole_word():
    wine = i18n.translate_template(tpl("wine"), "en")
    keys = {x["key"] for x in ai.scan_fields({**wine, "scan_prompt": "Operating notes"})}
    assert "rating" not in keys
    assert "rating" in {x["key"] for x in ai.scan_fields({**wine, "scan_prompt": "Ratings: from the critics"})}


def test_english_answers(chat, tmp_path):
    chat.lang = "en"
    wine = next(t for t in chat("GET", "/api/state")["templates"] if t["id"] == "wine")
    cat = chat("POST", "/api/categories", wine, 201)["category"]
    assert cat["name"] == "Wine" and cat["scan_prompt"] == prompts.WINE_SCAN_EN
    item = add(chat, cat, "Weißburgunder", price="1,200.50", format="0,750")
    assert item["data"] == {"price": 1200.5, "format": 0.75}
    error = chat("POST", f"/api/categories/{cat['id']}/items", {"name": "", "quantity": 1, "data": {}}, 400)["error"]
    assert error == "Name is missing"
    chat.reply = "Try the Weißburgunder."
    assert chat.say(cat)[1]["content"] == f"Try the [Weißburgunder](item:{item['id']})."
    system = chat.calls[-1]["system"]
    assert "Answer in English" in system and "German" not in system and "Quantity: 1 bottle" in system
    chat.reply = '{"name": "x", "data": {}}'
    chat("POST", f"/api/categories/{cat['id']}/analyze", {"name": "x"})
    assert "free text in English" in chat.calls[-1]["messages"][0]["content"]
    chat.reply = RuntimeError()
    assert "did not answer" in chat.say(cat)[1]["content"]
    export = chat.client.get("/api/export?lang=en")
    assert "collections-" in export.headers["Content-Disposition"]
    with zipfile.ZipFile(io.BytesIO(export.data)) as archive:
        table = archive.read("tables/01 Wine.csv").decode("utf-8-sig")
    assert table.startswith("Name,Quantity,Type,Vintage")


def test_german_numbers_keep_the_decimal_comma():
    assert catalog.coerce("number", "1,200", "de") == 1.2
    assert catalog.coerce("number", "1,200", "en") == 1200
