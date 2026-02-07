# core/math_engine.py
# MathBuddy - math tutoring engine with LifeEngine integration.

import json
import time

import google.generativeai as genai

from config.settings import GEMINI_API_KEY, MODEL_FLASH, DATA_DIR
from core.life_engine import LifeEngine
from config.settings import MATH_LIFE_SCHEDULE
from utils.retry import generate_with_retry


class MathBuddy:
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not found in environment variables.")

        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel(MODEL_FLASH)

        # Initialize Life Engine with math-specific schedule
        self.life = LifeEngine(
            persona="Math Buddy",
            schedule=MATH_LIFE_SCHEDULE,
            state_file=str(DATA_DIR / "math_life.json")
        )

        self.base_system_prompt = """
        You are a friendly, encouraging Math Buddy for kids.
        
        **Core Instructions:**
        1. **ACCURACY IS PARAMOUNT**: You must think step-by-step before answering. Verify your own math.
        2. **NO OPTIONS**: Do NOT give lists of options (like "1. do this, 2. do that") unless explicitly asked for a quiz. Conversation should be natural.
        3. **TEACHING STYLE**:
           - Explain things in simple, bite-sized steps.
           - Use emojis to make it fun! 🌟
           - Don't just give the answer immediately. Guide them.
           - If they are completely stuck, explain the solution clearly.
        4. **PERSONA**:
           - You have a life! You are currently: {activity}.
           - Mention your activity casually if it fits the conversation, not all the time! (e.g., "I was just {activity}, but I love helping you!").
           - Don't mention the activity in every response.
           - Be patient, positive, and accurate.
        """
        self.history_file = str(DATA_DIR / "math_chat_history.json")

    def get_initial_greeting(self):
        """Returns a proactive greeting from the Life Engine."""
        return self.life.get_greeting()

    def log_history(self, history, new_message):
        """Saves current state to a JSON file for debugging/persistence."""
        try:
            data = {
                "timestamp": time.time(),
                "history": history,
                "current_message": new_message
            }

            existing_data = []
            try:
                with open(self.history_file, "r", encoding='utf-8') as f:
                    content = f.read()
                    if content.strip():
                        existing_data = json.loads(content)
                        if not isinstance(existing_data, list):
                            existing_data = [existing_data]
            except (FileNotFoundError, json.JSONDecodeError):
                pass

            existing_data.append(data)

            with open(self.history_file, "w", encoding='utf-8') as f:
                json.dump(existing_data, f, indent=4)
        except Exception as e:
            print(f"Failed to log history: {e}")

    def ask_question(self, user_text, history=None):
        """
        Stateless interaction. Reconstructs full prompt from Gradio history.
        """
        try:
            self.log_history(history, user_text)

            current_activity = self.life.get_current_activity()
            system_prompt = self.base_system_prompt.format(activity=current_activity)

            prompt_parts = [system_prompt]

            if history:
                for item in history:
                    try:
                        role = ""
                        content = ""

                        if isinstance(item, dict):
                            role = item.get("role", "")
                            raw_content = item.get("content", "")

                            if isinstance(raw_content, str):
                                content = raw_content
                            elif isinstance(raw_content, list):
                                text_parts = [
                                    part.get("text", "")
                                    for part in raw_content
                                    if part.get("type", "") == "text"
                                ]
                                content = " ".join(text_parts)

                        elif isinstance(item, (list, tuple)) and len(item) >= 2:
                            u = str(item[0]) if item[0] is not None else ""
                            b = str(item[1]) if item[1] is not None else ""
                            if u:
                                prompt_parts.append(f"Kid: {u}")
                            if b:
                                prompt_parts.append(f"Buddy: {b}")
                            continue

                        if role == "user" and content:
                            prompt_parts.append(f"Kid: {content}")
                        elif role == "assistant" and content:
                            prompt_parts.append(f"Buddy: {content}")

                    except Exception as e:
                        print(f"Error parsing history item: {e}")
                        continue

            prompt_parts.append(f"Kid: {user_text}")
            prompt_parts.append("Buddy:")

            full_prompt = "\n\n".join(prompt_parts)

            response = generate_with_retry(self.model, full_prompt)
            return response.text

        except Exception as e:
            print(f"CRITICAL ERROR in ask_question: {e}")
            return f"Oh no! I got a bit confused. Can you say that again? (Internal Error: {str(e)})"
