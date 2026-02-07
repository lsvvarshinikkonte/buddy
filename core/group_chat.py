# core/group_chat.py
import google.generativeai as genai
from config.settings import GEMINI_API_KEY, MODEL_FLASH_LATEST

class GroupChatManager:
    def __init__(self):
        self.jon_context = []
        self.juan_context = []
        self.history = []  # shared conversation history

        # Configure Gemini
        if GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel(MODEL_FLASH_LATEST)
        else:
            raise ValueError("Missing GEMINI_API_KEY in settings.py or .env")

    def _generate_reply(self, speaker, message, history, persona):
        """Generate AI reply given a persona and message"""
        context_str = "\n".join(
            [f"{h['role']}: {h['content']}" for h in history[-10:]]
        )

        prompt = f"""
You are {speaker}.
Persona: {persona}

Current conversation:
{context_str}

The latest message: "{message}"

Respond in a friendly, natural way. 
If you are Juan, use some Spanish words (with English meaning if needed).
If you are Jon, act like a friend who's learning Spanish and sometimes asks Juan for help.

Make your reply short, fun, and kid-friendly.
"""

        response = self.model.generate_content(prompt)
        return response.text.strip() if response and response.text else "..."

    def kid_message(self, username, message):
        """Process kid's message in the group chat"""
        self.history.append({"role": username, "content": message})

        # Jon replies
        jon_reply = self._generate_reply(
            "Jon",
            message,
            self.history,
            "Jon is the kid's AI buddy, learning Spanish from Juan."
        )
        self.history.append({"role": "Jon", "content": jon_reply})

        # Juan replies (based on kid + Jon’s latest reply)
        juan_reply = self._generate_reply(
            "Juan",
            jon_reply,
            self.history,
            "Juan is Jon's Spanish-speaking friend who helps teach Spanish casually."
        )
        self.history.append({"role": "Juan", "content": juan_reply})

        return self.history

    def start_group_chat(self, username):
        """Intro when kid joins - with some pre-existing Jon & Juan chat"""
        # Pre-existing conversation before kid arrives
        pre_chat = [
            {"role": "Jon", "content": "Hey Juan, remember how you taught me 'Hola'? 😄"},
            {"role": "Juan", "content": "Sí, Jon! And yesterday we learned '¿Cómo estás?' — it means 'How are you?' in Spanish."},
            {"role": "Jon", "content": "Right! I practiced with my dog... he didn’t answer though 😂"},
            {"role": "Juan", "content": "Haha, dogs don't talk, amigo! But you’re getting better at Spanish!"}
        ]

        # Intro when kid joins
        intro = [
            {"role": "Juan", "content": f"Oye Jon! Who's this? Hola {username}! 👋 Bienvenido!"},
            {"role": "Jon", "content": f"This is my friend {username}! Juan, they might wanna learn some Spanish too! 😄"}
        ]

        self.history.extend(pre_chat + intro)
        return self.history

