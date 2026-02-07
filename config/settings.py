# config/settings.py
# Centralized configuration for the unified Wishgranters application.

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- API Keys ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# --- Model Constants ---
MODEL_FLASH = "models/gemini-2.0-flash"                # Math, Story, Game
MODEL_FLASH_LATEST = "models/gemini-2.0-flash"           # Buddy Chat, Game

# --- Deployment detection ---
# Hugging Face Spaces sets SPACE_ID automatically.
IS_HF_SPACE = bool(os.getenv("SPACE_ID"))

# --- Base Paths ---
BASE_DIR = Path(__file__).resolve().parent.parent

if IS_HF_SPACE:
    # HF Spaces provides a persistent /data mount that survives restarts.
    DATA_DIR = Path("/data")
else:
    DATA_DIR = BASE_DIR / "data"

CHAT_HISTORY_DIR = DATA_DIR / "chat_history"
STORY_SESSIONS_DIR = DATA_DIR / "story_sessions"
GAME_SESSIONS_DIR = DATA_DIR / "game_sessions"

# Ensure data directories exist
for d in [DATA_DIR, CHAT_HISTORY_DIR, STORY_SESSIONS_DIR, GAME_SESSIONS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# --- LifeEngine Schedules (per-buddy personality) ---
BUDDY_LIFE_SCHEDULE = {
    "morning": ["reading comics 📚", "listening to a podcast 🎧", "stretching and yawning 🥱"],
    "afternoon": ["exploring the park 🌳", "building a fort 🏰", "hanging out with friends 👋"],
    "evening": ["watching a movie 🍿", "playing board games 🎲", "chilling with music 🎶"],
    "night": ["dreaming about adventures 💤", "counting stars 🌟", "recharging my brain 🔋"]
}

MATH_LIFE_SCHEDULE = {
    "morning": ["eating breakfast 🥞", "getting ready for school 🎒", "reading a comic 📚"],
    "afternoon": ["doing homework 📝", "playing in the park 🌳", "drawing a robot 🤖"],
    "evening": ["having dinner 🍝", "watching a cartoon 📺", "brushing teeth 🪥"],
    "night": ["sleeping 😴", "dreaming about numbers 🐑", "recharging battery 🔋"]
}

STORY_LIFE_SCHEDULE = {
    "morning": ["dreaming up new characters 🧙", "reading fairy tales 📖", "doodling in my journal ✏️"],
    "afternoon": ["writing in my notebook 📓", "visiting the library 📚", "acting out scenes 🎭"],
    "evening": ["reading bedtime stories 🌙", "imagining new worlds 🌍", "drawing comic strips 🖊️"],
    "night": ["dreaming about story plots 💭", "snoring softly 😴", "recharging my imagination ✨"]
}
