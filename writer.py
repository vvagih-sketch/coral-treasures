"""
writer.py - parses daily quotes from '365 ancient positive quotes.txt', picks random unused quotes without repetition, and generates Instagram captions.
"""
import json
import os
import random
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
QUOTES_PATH = os.path.join(HERE, "365 ancient positive quotes.txt")
USED_QUOTES_PATH = os.path.join(HERE, "output", "used_quotes.json")


def load_quotes():
    quotes = []
    if not os.path.exists(QUOTES_PATH):
        return [{"number": 1, "quote": "Enjoy life on earth, but do not become attached to it, for it is transitory.", "tradition": "Ancient Egyptian"}]

    with open(QUOTES_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            m = re.match(r"^(\d+)\.\s+(.*?)\s+\((.*?)\)$", line)
            if m:
                num, text, tradition = m.groups()
                quotes.append({"number": int(num), "quote": text.strip('"'), "tradition": tradition})
    if not quotes:
        quotes.append({"number": 1, "quote": "Peace is the fruit of activity, not of sleep.", "tradition": "Ancient Egyptian"})
    return quotes


def load_used_quotes():
    if os.path.exists(USED_QUOTES_PATH):
        with open(USED_QUOTES_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_used_quotes(used):
    os.makedirs(os.path.dirname(USED_QUOTES_PATH), exist_ok=True)
    with open(USED_QUOTES_PATH, "w", encoding="utf-8") as f:
        json.dump(used, f, indent=2)


def quote_for_day(day):
    quotes = load_quotes()
    used = load_used_quotes()
    day_str = day.isoformat()

    if day_str in used:
        num = used[day_str]
        match = next((q for q in quotes if q["number"] == num), None)
        if match:
            return match

    used_numbers = set(used.values())
    available = [q for q in quotes if q["number"] not in used_numbers]

    if not available:
        used = {}
        save_used_quotes(used)
        available = quotes

    rng = random.Random(day.toordinal() * 37)
    chosen = rng.choice(available)

    used[day_str] = chosen["number"]
    save_used_quotes(used)

    return chosen


def build_caption(q):
    quote_text = q["quote"]
    tradition = q["tradition"]

    body = f"✨ Ancient wisdom from {tradition} to anchor your day in peace and positivity.\n\nTake a slow, deep breath and let this truth resonate within you today. 🌊🌿"
    cta = "Drop a 💙 if this speaks to you, and tag someone who needs a moment of calm today."
    tags = "#coralcleansing #dailywisdom #ancientwisdom #positiveenergy #mindfulmoments #peacefulmind #wisdomquotes #coral_treasures"

    return f'"{quote_text}"\n\n{body}\n\n{cta}\n\n{tags}'


def generate_day(day, save=False):
    q = quote_for_day(day)
    caption = build_caption(q)
    result = {
        "date": day.isoformat(),
        "number": q["number"],
        "quote": q["quote"],
        "tradition": q["tradition"],
        "caption": caption
    }
    if save:
        folder = os.path.join(HERE, "output")
        os.makedirs(folder, exist_ok=True)
        # Save as readings_YYYY-MM-DD.json for prepare.py
        with open(os.path.join(folder, f"readings_{day.isoformat()}.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        # Also save in dated folder
        dated_folder = os.path.join(folder, day.isoformat())
        os.makedirs(dated_folder, exist_ok=True)
        with open(os.path.join(dated_folder, f"reading_{day.isoformat()}.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
    return result


if __name__ == "__main__":
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    print(json.dumps(generate_day(d, save=True), indent=2, ensure_ascii=False))
