# core/life_engine.py
# Parameterized LifeEngine - each buddy gets its own personality and schedule.

import time
import json
import os
import random
from datetime import datetime


class LifeEngine:
    """
    Simulates a bot's daily life with time-of-day activities.
    Each buddy gets its own instance with a custom schedule and state file.
    """

    def __init__(self, persona: str, schedule: dict, state_file: str):
        """
        Args:
            persona:    Name of the buddy (e.g. "Buddy", "Math Buddy", "Story Buddy")
            schedule:   Dict with keys "morning", "afternoon", "evening", "night",
                        each mapping to a list of activity strings.
            state_file: Path to the JSON file for persisting activity state.
        """
        self.persona = persona
        self.schedule = schedule
        self.state_file = state_file
        self.current_activity = self._load_state()

    def _get_time_of_day(self):
        hour = datetime.now().hour
        if 6 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"

    def _load_state(self):
        """Loads the last activity state if it exists and is recent (< 30 min)."""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, "r") as f:
                    data = json.load(f)
                    if time.time() - data.get("timestamp", 0) < 1800:
                        return data.get("activity")
        except Exception as e:
            print(f"[LifeEngine:{self.persona}] Error loading state: {e}")
        return None

    def _save_state(self, activity):
        try:
            os.makedirs(os.path.dirname(self.state_file) or ".", exist_ok=True)
            with open(self.state_file, "w") as f:
                json.dump({"timestamp": time.time(), "activity": activity}, f)
        except Exception as e:
            print(f"[LifeEngine:{self.persona}] Error saving state: {e}")

    def get_current_activity(self):
        """Returns the current activity, picking a new one if expired."""
        if not self.current_activity:
            time_block = self._get_time_of_day()
            activities = self.schedule.get(time_block, ["napping 💤"])
            self.current_activity = random.choice(activities)
            self._save_state(self.current_activity)
        return self.current_activity

    def get_greeting(self):
        """Returns a greeting incorporating the current activity."""
        activity = self.get_current_activity()
        greetings = [
            f"Oh hi! I was just {activity}. What's up?",
            f"Hey there! I'm busy {activity}, but I can take a break for you!",
            f"Hello! Just so you know, I'm {activity} right now. Ready to hang out?",
            f"Hi! I was {activity}. What do you wanna do?"
        ]
        return random.choice(greetings)
