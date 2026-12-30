"""The one door to the model. Everything else in the lab calls ask()."""
import hashlib
import json
import time

from app import practice_model
from app.settings import ROOT, SETTINGS, mode

CACHE = ROOT / ".eval_cache"         # live answers, saved so repeats are free
calls = []                           # one record per call in this session


class SpendLimit(Exception):
    pass


def spent():
    return sum(c["usd"] for c in calls)


def price(role, tokens_in, tokens_out):
    s = SETTINGS[role]
    return (tokens_in * s["usd_per_million_in"] + tokens_out * s["usd_per_million_out"]) / 1e6


def estimate(prompts, role="answer", tokens_out=400):
    """A rough cost before you run: about 3 characters per token."""
    return sum(price(role, len(p) / 3, tokens_out) for p in prompts)


def ask(prompt, role="answer"):
    """Send one prompt and return the reply text. role is 'answer' or 'judge'."""
    if mode() == "practice":
        calls.append({"role": role, "from": "practice", "usd": 0.0, "seconds": 0.0})
        return practice_model.reply(prompt, role)

    s = SETTINGS[role]
    key = hashlib.sha256(json.dumps([s["model"], s["effort"], prompt]).encode()).hexdigest()
    saved = CACHE / f"{key}.json"
    if saved.exists():
        record = json.loads(saved.read_text())
        calls.append({"role": role, "from": "saved", "usd": 0.0, "seconds": record["seconds"]})
        return record["text"]

    limit = SETTINGS["limits"]["spend_usd"]
    if spent() + estimate([prompt], role) > limit:
        raise SpendLimit(f"Stopped at ${spent():.3f}. The limit in settings.toml is ${limit:.2f}.")

    start = time.perf_counter()
    try:
        message = _client().messages.create(
            model=s["model"],
            max_tokens=s["max_tokens"],
            output_config={"effort": s["effort"]},
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as error:
        if getattr(error, "status_code", None) == 401:
            raise SystemExit("Anthropic did not accept the API key. Check .env, then restart the notebook.") from None
        raise
    seconds = round(time.perf_counter() - start, 2)
    # A reply can hold thinking blocks as well as text, so keep only the text.
    text = "".join(block.text for block in message.content if block.type == "text").strip()
    usd = price(role, message.usage.input_tokens, message.usage.output_tokens)
    calls.append({"role": role, "from": "live", "usd": usd, "seconds": seconds})
    if not text:
        raise RuntimeError(f"No text came back (stop reason: {message.stop_reason}). "
                           "Try a larger max_tokens in settings.toml.")
    CACHE.mkdir(exist_ok=True)
    saved.write_text(json.dumps({"text": text, "seconds": seconds, "model": s["model"]}))
    return text


def ask_claude(prompt):
    """The name used in the hosted tutorial."""
    return ask(prompt, "answer")


_saved_client = None


def _client():
    global _saved_client
    if _saved_client is None:
        import anthropic
        _saved_client = anthropic.Anthropic()        # reads ANTHROPIC_API_KEY
    return _saved_client
