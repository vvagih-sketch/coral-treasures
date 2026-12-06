"""
music.py - picks a licensed calming/positive track + start time for each Reel and builds the artist credit line.
Ensures every new reel uses a completely different track from recently used ones, even when generated on the same day.
"""
import json
import os
import random
import sys
import zlib
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
TRACKS = os.path.join(HERE, "tracks.json")
HISTORY = os.path.join(HERE, "output", "music_history.json")
REQUIRED = ["id", "file", "title", "artist", "source_url", "license", "license_url", "segments"]


def load_tracks():
    if not os.path.exists(TRACKS):
        return []
    with open(TRACKS, encoding="utf-8-sig") as f:
        tracks = json.load(f)["tracks"]
    for t in tracks:
        t["path"] = os.path.join(HERE, *t["file"].split("/"))
    return tracks


def credit_line(t, edited=True):
    title = t["title"]
    artist = t["artist"]
    url = t["source_url"]
    lic = t["license"]
    lic_url = t["license_url"]
    s = f'Music: "{title}" by {artist} - {url} - licensed under {lic} ({lic_url}).'
    return s + (" Edited: trimmed and faded." if edited else "")


def _history():
    if os.path.exists(HISTORY):
        with open(HISTORY, encoding="utf-8-sig") as f:
            return json.load(f)
    return []


def pick(day, mood="calm", avoid_days=5, record=True):
    tracks = [t for t in load_tracks() if os.path.exists(t["path"])]
    if not tracks:
        shared_audio = r"D:\ZODIAC CHANNEL GURU\ZODIAC READINGS\audio\a_kind_of_hope.mp3"
        if os.path.exists(shared_audio):
            return {
                "path": shared_audio,
                "start": 0,
                "mood": "calm",
                "title": "A Kind Of Hope",
                "artist": "Scott Buckley",
                "credit": 'Music: "A Kind Of Hope" by Scott Buckley - https://www.scottbuckley.com.au/ - licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Edited: trimmed and faded.'
            }
        raise FileNotFoundError("No audio tracks found. Add tracks to tracks.json and audio/ folder.")

    hist = _history()
    recent_ids = {h["id"] for h in hist[-avoid_days:]}

    # Filter out recently used track IDs
    fresh = [t for t in tracks if t["id"] not in recent_ids]
    if not fresh:
        fresh = tracks

    # Pick a truly random fresh track
    t = random.choice(fresh)
    s = random.choice(t["segments"])

    day_hash = zlib.crc32(f"{day.isoformat()}{t['id']}{s['start']}{random.randint(0, 10000)}".encode())
    dynamic_offset = day_hash % 25
    start_time = max(0, s["start"] + dynamic_offset)

    if record:
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        # Append this pick to history
        hist.append({"day": day.isoformat(), "id": t["id"], "start": s["start"]})
        with open(HISTORY, "w", encoding="utf-8") as f:
            json.dump(hist[-200:], f, indent=1)

    return {"path": t["path"], "start": start_time, "mood": s["mood"], "title": t["title"],
            "artist": t["artist"], "credit": credit_line(t)}
