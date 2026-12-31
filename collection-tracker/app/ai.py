"""AI photo recognition: provider calls (ported from Wine Tracker) and the
category-driven prompt."""
import json
import re
from datetime import date

import prompts
from catalog import coerce
from i18n import tr

_AI_OPENAI_COMPAT = {
    "openai": {
        "key_opt": "openai_api_key", "model_opt": "openai_model",
        "default_model": "gpt-5.5", "base_url": None,
        "token_kwarg": "max_completion_tokens",
    },
    "openrouter": {
        "key_opt": "openrouter_api_key", "model_opt": "openrouter_model",
        "default_model": "anthropic/claude-opus-4.8",
        "base_url": "https://openrouter.ai/api/v1",
        "token_kwarg": "max_completion_tokens",
    },
    "openai_compatible": {
        "key_opt": "openai_compatible_api_key", "model_opt": "openai_compatible_model",
        "default_model": "", "base_url_opt": "openai_compatible_base_url",
        "key_fallback": "none",
        "token_kwarg": "max_tokens",
    },
    "minimax": {
        "key_opt": "minimax_api_key", "model_opt": "minimax_model",
        "default_model": "MiniMax-M3", "base_url": "https://api.minimaxi.chat/v1",
        "token_kwarg": "max_tokens",
    },
    "mistral": {
        "key_opt": "mistral_api_key", "model_opt": "mistral_model",
        "default_model": "mistral-medium-latest", "base_url": "https://api.mistral.ai/v1",
        "token_kwarg": "max_tokens",
    },
}

_AI_PROVIDERS = {"anthropic", "ollama", *_AI_OPENAI_COMPAT}

# Generous, because reasoning models spend part of it before answering.
_AI_MAX_OUTPUT_TOKENS = 16000


def _call_ai_anthropic(messages, system_prompt, opts, image_b64, media_type, timeout=None):
    """Call the Anthropic API with chat-shaped messages and an optional image."""
    import anthropic
    api_key = opts.get("anthropic_api_key", "").strip()
    model = opts.get("anthropic_model", "claude-opus-5-6").strip() or "claude-opus-5-6"
    client = anthropic.Anthropic(api_key=api_key, **({"timeout": timeout} if timeout else {}))
    if image_b64 and messages and messages[-1]["role"] == "user":
        last = messages[-1]
        messages = messages[:-1] + [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": image_b64}},
            {"type": "text", "text": last["content"]},
        ]}]
    kwargs = {"model": model, "max_tokens": _AI_MAX_OUTPUT_TOKENS, "messages": messages}
    if system_prompt:
        kwargs["system"] = system_prompt
    message = client.messages.create(**kwargs)
    return "".join(block.text for block in message.content if block.type == "text")


def _ollama_context(messages):
    """Ollama silently cuts prompts beyond its small default context, so size it to fit."""
    needed = sum(len(m["content"]) for m in messages) // 3 + 3000  # photo and answer
    return next((n for n in (4096, 8192, 16384) if n >= needed), 32768)


def _call_ai_ollama(messages, system_prompt, opts, image_b64, media_type, timeout=None):
    """Call a local Ollama API with chat-shaped messages and an optional image."""
    import requests as req
    host = opts.get("ollama_host", "http://localhost:11434").strip().rstrip("/")
    model = opts.get("ollama_model", "llama3.2-vision").strip() or "llama3.2-vision"
    if image_b64 and messages and messages[-1]["role"] == "user":
        last = messages[-1]
        messages = messages[:-1] + [{"role": "user", "content": last["content"], "images": [image_b64]}]
    if system_prompt:
        messages = [{"role": "system", "content": system_prompt}] + messages
    response = req.post(
        f"{host}/api/chat",
        json={"model": model, "messages": messages, "stream": False,
              "options": {"num_ctx": _ollama_context(messages)}},
        timeout=timeout or 120,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def _call_ai_openai_compat(provider, messages, system_prompt, opts, image_b64, media_type, timeout=None):
    """Call an OpenAI-compatible API, parameterized by _AI_OPENAI_COMPAT."""
    from openai import OpenAI
    cfg = _AI_OPENAI_COMPAT[provider]
    api_key = opts.get(cfg["key_opt"], "").strip() or cfg.get("key_fallback", "")
    model = opts.get(cfg["model_opt"], "").strip() or cfg["default_model"]
    if "base_url_opt" in cfg:
        base_url = opts.get(cfg["base_url_opt"], "").strip().rstrip("/")
    else:
        base_url = cfg["base_url"]
    client = OpenAI(api_key=api_key, base_url=base_url, **({"timeout": timeout} if timeout else {}))
    if image_b64 and messages and messages[-1]["role"] == "user":
        last = messages[-1]
        messages = messages[:-1] + [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{image_b64}"}},
            {"type": "text", "text": last["content"]},
        ]}]
    if system_prompt:
        messages = [{"role": "system", "content": system_prompt}] + messages
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        **{cfg["token_kwarg"]: _AI_MAX_OUTPUT_TOKENS},
    )
    return response.choices[0].message.content


def _call_ai(provider, messages, system_prompt, opts, image_b64=None, media_type=None, timeout=None):
    """Dispatch a chat-shaped request to the configured AI provider.

    timeout (seconds) overrides the provider default; local
    CPU-only models can take minutes per photo.
    """
    if provider == "anthropic":
        return _call_ai_anthropic(messages, system_prompt, opts, image_b64, media_type, timeout)
    if provider == "ollama":
        return _call_ai_ollama(messages, system_prompt, opts, image_b64, media_type, timeout)
    if provider in _AI_OPENAI_COMPAT:
        return _call_ai_openai_compat(provider, messages, system_prompt, opts, image_b64, media_type, timeout)
    raise ValueError(f"Unknown AI provider: {provider}")


def is_configured(opts):
    provider = opts.get("ai_provider", "none")
    if provider == "anthropic":
        return bool(opts.get("anthropic_api_key"))
    if provider == "ollama":
        return bool(opts.get("ollama_host"))
    if provider == "openai_compatible":
        return bool(opts.get("openai_compatible_base_url") and opts.get("openai_compatible_model"))
    cfg = _AI_OPENAI_COMPAT.get(provider)
    return bool(cfg and opts.get(cfg["key_opt"]))


# Facts about the owner's copy. No photo shows them, and small models invent them
# when asked. They are only requested if the category's instructions name them.
OWNER_FIELDS = set("""purchased_on purchased_at location rating lent_to min_stock price value opened_on
frozen_on homemade seen read read_on ripped cleaned_on status complete missing playtime last_played finished_on
last_service next_service warranty_until receipt insured papers certificate ip person owner from decision stored_on
fertilized_on repotted_on repot_due dried_on fill_level condition media_condition sleeve_condition""".split())

# Can only be read from the item itself, so they are not requested without a photo.
PHOTO_FIELDS = set("""ean isbn serial catalog_no reference article_no code best_before valid_until roasted_on
status box manual foil grading grade box_no remaining pot_size""".split())

FORMATS = {
    "text": "short text", "textarea": "text", "number": "plain number without unit",
    "price": "plain number without currency", "select": "exactly one of the options",
    "tags": "list of short strings", "bool": "true or false", "rating": "whole number from 1 to 5",
    "date": "YYYY-MM-DD", "expiry": "YYYY-MM-DD", "year": "4-digit number", "expiry_year": "4-digit number",
    "minstock": "whole number", "url": "web address",
}


def field_spec(field):
    spec = {"key": field["key"], "label": field["label"], "format": FORMATS[field["type"]]}
    if field["options"]:
        spec["options"] = field["options"]
    if field["unit"]:
        spec["unit"] = field["unit"]
        if field["type"] == "number":
            spec["format"] = f"plain number in the unit \"{field['unit']}\", converted if necessary"
    return spec


def names(text, label):
    """Whether a text mentions a label, also in the plural ("ratings", but not "operating")."""
    return re.search(rf"(?<!\w){re.escape(label.casefold())}\w{{0,2}}(?!\w)", text) is not None


def scan_fields(category, has_image=True):
    """The visible fields the AI can answer. Web links only on request, as models invent them."""
    text = category["scan_prompt"].casefold()
    labels = [x["label"].casefold() for x in category["fields"]]

    def wanted(label):
        rest = text
        for other in labels:  # "Age rating" does not ask for "Rating"
            if label.casefold() in other and label.casefold() != other:
                rest = rest.replace(other, "")
        return names(rest, label)
    return [x for x in category["fields"] if not x["hidden"]
            and (has_image or x["key"] not in PHOTO_FIELDS)
            and (x["key"] not in OWNER_FIELDS and x["type"] != "url" or wanted(x["label"]))]


FREE_TEXT = {"de": 'German (Swiss spelling, "ss" instead of "ß")', "en": "English"}


def build_prompt(category, fields, known=None, has_image=True, lang="de"):
    task = (f"The photo shows an item for the collection \"{category['name']}\"." if has_image else
            f"The user adds an item to the collection \"{category['name']}\", without a photo.")
    parts = [f"{task}\nIdentify it and fill in the fields below. Today is {date.today().isoformat()}.",
             "Fields:\n" + "\n".join(json.dumps(field_spec(x), ensure_ascii=False) for x in fields)]
    if known:
        parts.append("The user already entered this. Treat it as correct:\n"
                     + json.dumps(known, ensure_ascii=False))
    parts.append(f"""General rules:
- Return ONLY a JSON object: {{"name": "<{category['name_label']}>", "data": {{"<key>": <value>}}}}
- Copy names and numbers exactly as printed.
- Use what is visible, plus facts you reliably know about exactly this item.
- Leave out every field you are not sure about. Never guess prices, dates, codes or condition.
- Write free text in {FREE_TEXT[lang]}; keep proper names as they are.""")
    if category["scan_prompt"]:
        parts.append("Instructions for this collection. They take precedence over the general rules, "
                     "also where they ask for estimates:\n" + category["scan_prompt"])
    return "\n\n".join(parts)


def spelling(text, lang):
    """German texts use Swiss spelling."""
    return text.replace("ß", "ss") if lang == "de" else text


def clean_value(field, value, lang="de"):
    """Fit a value from the model to the field; None if it does not fit."""
    if field["type"] == "number" and isinstance(value, str) and field["unit"]:
        value = value.strip().removesuffix(field["unit"]).strip()
    try:
        value = coerce(field["type"], value, lang)
    except ValueError:
        return None
    if field["type"] == "select" and value not in field["options"]:
        return None
    if field["type"] == "textarea" and value:
        return spelling(value, lang)
    if field["type"] == "tags" and value:
        # The form separates tags with commas, so none may stay inside a tag.
        return [re.sub(r",\s*", "/", x) for x in value]
    return value


def parse_answer(raw, fields, lang="de"):
    """Turn the model answer into (name, data), dropping values that do not fit."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON in the answer")
    answer = json.loads(raw[start:end + 1])
    values = answer.get("data")
    if not isinstance(values, dict):
        values = {}
    data = {}
    for field in fields:
        value = clean_value(field, values.get(field["key"]), lang)
        if value is not None:
            data[field["key"]] = value
    name = answer.get("name")
    return (name.strip()[:300] if isinstance(name, str) else ""), data


def analyze(opts, category, image_b64=None, media_type=None, known=None, lang="de"):
    fields = scan_fields(category, bool(image_b64))
    prompt = build_prompt(category, fields, known, bool(image_b64), lang)
    raw = _call_ai(opts["ai_provider"], [{"role": "user", "content": prompt}], None, opts,
                   image_b64=image_b64, media_type=media_type, timeout=280)
    return parse_answer(raw or "", fields, lang)


# ── Assistant ────────────────────────────────────────────────────────────────

MAX_LIST_CHARS = 50_000


def _plain(field, value, lang):
    if value is True:
        return tr("Ja", lang).lower()
    text = ", ".join(value) if isinstance(value, list) else str(value)
    text = " ".join(text.split())[:300]
    return f"{text} {field['unit']}" if field["unit"] else text


def collection_text(category, items, question="", lang="de"):
    """The items as one line each. Long lists keep the best matches for the question."""
    fields = [x for x in category["fields"] if not x["hidden"] and x.get("chat", True)]
    words = {w for w in re.findall(r"\w{3,}", question.casefold())}
    stock, used_up = [], []
    for item in items:
        if not item["quantity"]:
            used_up.append(f"- [ID:{item['id']}] {item['name']}")
            continue
        unit = category["unit_one"] if item["quantity"] == 1 else category["unit_many"]
        parts = [f"- [ID:{item['id']}] {item['name']}", f"{tr('Menge', lang)}: {item['quantity']} {unit}"]
        parts += [f"{x['label']}: {_plain(x, item['data'][x['key']], lang)}" for x in fields if x["key"] in item["data"]]
        stock.append(" | ".join(parts))
    total = sum(map(len, stock)) + sum(map(len, used_up))
    note = ""
    if total > MAX_LIST_CHARS:
        kept, size = [], 0
        for line in sorted(stock, key=lambda x: -sum(w in x.casefold() for w in words)):
            size += len(line)
            if size > MAX_LIST_CHARS:
                break
            kept.append(line)
        note = (f"\n(The list is too long: only {len(kept)} of {len(stock)} entries in stock are shown, those that "
                "match the question best. Say so if it matters for the answer.)")
        stock, used_up = kept, []
    text = "\n".join(stock) or "(empty)"
    if used_up:
        text += "\n\nUsed up (quantity 0, not in stock):\n" + "\n".join(used_up)
    # Nothing in the data may close the block early.
    return text.replace("</collection", "< /collection") + note


ANSWER_IN = {
    "de": 'Answer in German with Swiss spelling: always "ss", never "ß". Do not write in dialect. Address the user with "du".',
    "en": "Answer in English, unless the user writes in another language.",
}


def chat_system_prompt(category, items, photos=0, attached=False, question="", lang="de"):
    in_stock = sum(1 for i in items if i["quantity"])
    parts = [
        category["chat_prompt"] or tr(prompts.DEFAULT_CHAT, lang),
        ANSWER_IN[lang],
        f"Today's date is {date.today().isoformat()}.",
        f"The collection \"{category['name']}\" has {in_stock} entries in stock:\n<collection>\n"
        f"{collection_text(category, items, question, lang)}\n</collection>",
        prompts.CHAT_RULES,
        "Keys for \"data\" in this collection:\n" + "\n".join(
            json.dumps(field_spec(x), ensure_ascii=False) for x in category["fields"] if not x["hidden"]),
    ]
    if photos:
        parts.append(f"Photos uploaded in this conversation: {photos}, numbered 1 to {photos} in order. "
                     + ("The newest one is attached." if attached else "None is attached now."))
    return "\n\n".join(parts)


ACTION_TAG = re.compile(r"\[(ADD|EDIT|DELETE)_ITEM\]")
ACTION_BLOCK = re.compile(r"\[(ADD|EDIT|DELETE)_ITEM\](.*?)(?:\[/\1_ITEM\]|$)", re.DOTALL)
ITEM_LINK = re.compile(r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(item:(\d+)\)")


def split_action(text):
    """(visible text, action or None, its JSON object or None if unreadable)."""
    block = ACTION_BLOCK.search(text)
    if not block:
        return text.strip(), None, None
    shown = re.sub(r"```\w*\s*$", "", text[:block.start()]).strip()
    body, data = block.group(2), None
    try:
        data = json.loads(body[body.find("{"):body.rfind("}") + 1])
    except ValueError:
        pass
    return shown, block.group(1).lower(), data if isinstance(data, dict) else None


def tidy_reply(text, items, lang="de"):
    """Remove leftovers of the list format and make sure items are linked correctly."""
    ids = {i["id"] for i in items}
    text = ITEM_LINK.sub(lambda m: m.group(0) if int(m.group(2)) in ids else m.group(1), spelling(text, lang))
    text = re.sub(r"\s*\[ID:\s*\d+\]", "", text).strip()
    # Small models rarely write the links. Add them where a name is unambiguous.
    names = {}
    for item in items:
        names.setdefault(spelling(item["name"], lang).lower(), []).append(item["id"])
    linked = {int(m.group(2)) for m in ITEM_LINK.finditer(text)}
    unique = {n: found[0] for n, found in names.items() if len(found) == 1 and len(n) >= 4}
    if not unique:
        return text
    pattern = re.compile(r"\[[^\]]*\]\([^)]*\)|(?<!\w)(" + "|".join(
        re.escape(n) for n in sorted(unique, key=len, reverse=True)) + r")(?!\w)", re.IGNORECASE)

    def link(match):
        item_id = unique.get((match.group(1) or "").lower())
        if item_id is None or item_id in linked:
            return match.group(0)
        linked.add(item_id)
        return f"[{match.group(1)}](item:{item_id})"
    return pattern.sub(link, text)


def action_data(category, raw, lang="de"):
    """The usable field values of an action. None means: clear the field."""
    values = dict(raw.get("data")) if isinstance(raw.get("data"), dict) else {}
    # Small models put fields next to "data" or use the label as key.
    values = {**{k: v for k, v in raw.items() if k not in ("id", "name", "quantity", "data", "image_index")}, **values}
    data = {}
    for field in category["fields"]:
        if field["hidden"]:
            continue
        key = next((k for k in (field["key"], field["label"]) if k in values), None)
        if key is None:
            continue
        value = clean_value(field, values[key], lang)
        if value is not None or values[key] in (None, ""):
            data[field["key"]] = value
    return data


def chat(opts, system_prompt, messages, image_b64=None, media_type=None):
    provider = opts["ai_provider"]
    if opts.get("chat_model"):
        key = f"{provider}_model"
        opts = {**opts, key: opts["chat_model"]}
    return _call_ai(provider, messages, system_prompt, opts,
                    image_b64=image_b64, media_type=media_type, timeout=600) or ""
