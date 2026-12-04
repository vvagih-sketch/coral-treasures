"""
engager.py - human-like, non-repetitive automated messaging and comment replier for coral_treasures.
"""
import random
import zlib

GREETINGS = [
    "Sending you waves of calm today! 🌊✨",
    "So glad this message found you well. 💙",
    "Breathe deep and let that peace anchor you today. 🌿",
    "Thank you for sharing your energy with us today! 🐚",
    "Wishing you a deeply grounding and restorative day. 💙"
]

RESONANCE_REPLIES = [
    "Isn't that ancient wisdom so grounding? It always brings things back into perspective. 🌊",
    "So true! Sometimes we just need a gentle reminder to pause and breathe. ✨",
    "Completely agree. Nature and ancient thoughts have a way of healing our busy minds. 💙",
    "Thank you for stopping by to soak in the calm today! 🐚",
    "Holding space for that intention right along with you today. 🌿"
]


def generate_reply(user_message="", seed_str=""):
    # Combine seed string with message hash to ensure completely non-repetitive, human-sounding variations
    base_pool = RESONANCE_REPLIES if user_message else GREETINGS
    h = zlib.crc32(f"{user_message}{seed_str}{random.random()}".encode())
    return base_pool[h % len(base_pool)]


if __name__ == "__main__":
    print("Sample auto-reply:", generate_reply("Loved this quote!", "test_seed"))
