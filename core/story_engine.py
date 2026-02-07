# core/story_engine.py
# StoryBuddy - co-creative turn-based storytelling engine.
# Extracted from Strorybuddy/story_maker_prompted.py (UI code removed).

import re
import json
import random
import string
from datetime import datetime
from pathlib import Path
from typing import Optional, List

import google.generativeai as genai

from config.settings import GEMINI_API_KEY, MODEL_FLASH, STORY_SESSIONS_DIR, DATA_DIR, STORY_LIFE_SCHEDULE
from utils.story_context import build_story_context
from utils.retry import generate_with_retry
from core.life_engine import LifeEngine

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
GEMINI_MODEL = MODEL_FLASH

STORAGE_DIR = STORY_SESSIONS_DIR
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------
# Topic pools & helpers
# -----------------------
TOPIC_SUGGESTIONS = {
    "4-7": ["Silly Puppy", "Magic Tree", "Talking Cookie"],
    "8-10": ["Space Adventure", "Lost Dragon", "Mischievous Cloud"],
    "11-13": ["Time-Travel Mystery", "Robot Explorer", "Underground City"]
}

TOPIC_POOL = {
    "4-7": ["A dancing kitten", "A giggly cloud", "A friendly monster"],
    "8-10": ["A cat astronaut", "A secret map", "A tiny pirate"],
    "11-13": ["A hacker teen mystery", "A roaming robot band", "A hidden portal"]
}

TOPIC_BLACKLIST = ["sex", "drugs", "kill", "murder", "bomb", "suicide"]


def pick_random_topic_for_age(age: str) -> str:
    return random.choice(TOPIC_POOL.get(age, TOPIC_POOL["8-10"]))


def suggest_topics_for_age(age: str) -> List[str]:
    return TOPIC_SUGGESTIONS.get(age, TOPIC_SUGGESTIONS["8-10"])


def sanitize_topic(text: str) -> str:
    t = text.strip()
    t = t.strip(string.punctuation + " ")
    t = re.sub(r'\s+', ' ', t)
    return t


def is_topic_safe(topic: str) -> bool:
    low = topic.lower()
    for bad in TOPIC_BLACKLIST:
        if bad in low:
            return False
    return True


# -----------------------
# File/session helpers
# -----------------------
def session_file(session_id: str) -> Path:
    return STORAGE_DIR / f"{session_id}.json"


def save_session(session: dict):
    try:
        with open(session_file(session["session_id"]), "w", encoding="utf-8") as f:
            json.dump(session, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print("save_session error:", e)


def load_session(session_id: str) -> Optional[dict]:
    p = session_file(session_id)
    if not p.exists():
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("load_session error:", e)
        return None


def normalize_text(s: str) -> str:
    return re.sub(r'\s+', ' ', s.strip())


# -----------------------
# StoryBuddy class
# -----------------------
class StoryBuddy:
    def __init__(self):
        self.sessions = {}
        self.life = LifeEngine(
            persona="Story Buddy",
            schedule=STORY_LIFE_SCHEDULE,
            state_file=str(DATA_DIR / "story_life.json")
        )

    def _gen_session_id(self, username: str) -> str:
        uid = re.sub(r'[^a-z0-9]', '', username.lower())[:8] or "kid"
        ts = int(datetime.now().timestamp())
        return f"{uid}_{ts}_{random.randint(100, 999)}"

    def create_session(self, username: str, age: str = "8-10") -> dict:
        sid = self._gen_session_id(username)
        session = {
            "session_id": sid,
            "username": username,
            "age": age,
            "lines": [],
            "story_mode": False,
            "finished": False,
            "awaiting_confirm": False,
            "awaiting_topic": False,
            "awaiting_ready": False,
            "opener_topic": None,
            "last_invite": None,
            "topic": None,
            "turns": 0,
            "max_turns": 40
        }
        OPENERS = [
            "hey {name}! just chilling here -- what are you up to?",
            "hii {name}! i was kinda bored -- what about you?",
            "yo {name}! i was doing random stuff lol -- what's up?",
            "hey hey {name}! just hanging out -- how's your day going?",
            "hii {name}! i was drawing some silly things -- what are you doing?"
        ]

        opener = random.choice(OPENERS).format(name=username)

        if "drawing" in opener.lower() or "doodling" in opener.lower():
            session["opener_topic"] = "doodling"
        elif "chilling" in opener.lower() or "hanging" in opener.lower():
            session["opener_topic"] = "chilling"
        else:
            session["opener_topic"] = "random"

        session["lines"].append({"role": "assistant", "content": opener})
        self.sessions[sid] = session
        save_session(session)
        return session

    # -------------- Model call (Gemini 2.0 friendly) --------------
    def _call_model(self, prompt: str, *, max_tokens: int = 120, temperature: float = 0.95) -> str:
        if not GEMINI_API_KEY:
            print("No GEMINI_API_KEY found.")
            return ""
        try:
            model = genai.GenerativeModel(GEMINI_MODEL)
            response = generate_with_retry(
                model,
                prompt,
                generation_config={
                    "temperature": temperature,
                    "top_p": 0.95,
                    "max_output_tokens": max_tokens,
                },
            )
            text = ""
            if getattr(response, "text", None):
                text = response.text.strip()
            elif getattr(response, "candidates", None):
                try:
                    text = response.candidates[0].content.parts[0].text.strip()
                except Exception:
                    text = ""
            if text:
                text = text.replace("Buddy:", "").strip()
                return text
            return ""
        except Exception as e:
            print(f"Gemini error ({GEMINI_MODEL}): {e}")
            return ""

    def _generate_invite(self, session: dict, user_text: str) -> str:
        prompt = build_story_context(
            user_name=session["username"],
            age=session["age"],
            chat_history=session["lines"] + [{"role": "user", "content": user_text}],
            story_mode=False,
            topic=session.get("topic"),
            activity=self.life.get_current_activity()
        ) + """
Now continue as StoryBuddy. The user sounds a bit bored or free -- naturally suggest making a story together. You can either propose a fun topic idea yourself or ask them what they'd like. Be playful, not pushy. Reply in one or two short sentences.
"""
        resp = self._call_model(prompt, max_tokens=70, temperature=0.95)
        if resp:
            return re.split(r'(?<=[.!?])\s+', resp)[0]
        fallbacks = [
            "haha i'm kinda bored too -- wanna make a silly story together?",
            "ooh that sounds chill. want to cook up a quick story with me?",
            "nice -- how about we make a short story together for fun?"
        ]
        return random.choice(fallbacks)

    def _is_affirmative(self, text: str) -> bool:
        return bool(re.search(r'\b(yes+|yep+|yeah+|sure+|ok+|okay+|okayy+|ya+|yess+|lets|let\'s)\b', text, flags=re.I))

    def detect_story_start(self, text: str) -> bool:
        t = text.lower()
        triggers = ["story", "let's play", "lets play", "make a story", "i'm bored", "im bored", "bored", "play a story", "wanna play"]
        return any(tok in t for tok in triggers)

    def detect_finish(self, text: str) -> bool:
        return bool(re.search(r"\b(finish|done|the end|end|theend)\b", text.lower()))

    def _local_story_fallback(self, user_line: str, recent_assist_set=None) -> str:
        lower = user_line.lower()
        options = []
        if "space" in lower or "rocket" in lower:
            options = [
                "A tiny rocket winked and nudged us to come along.",
                "A small hatch popped open and a soft light floated out."
            ]
        elif "dog" in lower or "puppy" in lower:
            options = [
                "A silly dog put on a hat and tried to bake cookies.",
                "The dog wagged its tail and found a tiny map."
            ]
        else:
            options = [
                "And then a small sparkle appeared and everyone gasped.",
                "Suddenly, something tiny scuttled by and changed the plan.",
                "Right then, a tiny door opened in the ground."
            ]
        recent_assist_set = set(s.lower() for s in (recent_assist_set or []))
        filtered = [o for o in options if o.lower() not in recent_assist_set]
        if not filtered:
            base = random.choice(options)
            return base + " (and we all blinked in surprise)"
        return random.choice(filtered)

    # -----------------------
    # Main message handler
    # -----------------------
    def add_user_message(self, session_id: str, user_text: str) -> dict:
        session = self.sessions.get(session_id) or load_session(session_id)
        if not session:
            return {"error": "Session not found."}

        text = normalize_text(user_text)
        if session.get("finished"):
            return {"reply": "That story's already finished -- want to start a new one?"}

        # Quick inline: "let's play ... yes" -> immediate start flow
        if self.detect_story_start(text) and self._is_affirmative(text) and not session.get("story_mode"):
            invite = self._generate_invite(session, text)
            session["lines"].append({"role": "assistant", "content": invite})
            session["story_mode"] = True
            session["story_start_idx"] = len(session["lines"])
            session["awaiting_confirm"] = False
            session["last_invite"] = None
            starter = self._call_model(
                build_story_context(session["username"], session["age"], session["lines"], story_mode=True, topic=session.get("topic"), activity=self.life.get_current_activity()),
                max_tokens=80, temperature=0.95
            )
            starter = starter or self._local_story_fallback(text)
            session["lines"].append({"role": "assistant", "content": starter})
            save_session(session)
            return {"reply": starter}

        # Append user's message into history
        session["lines"].append({"role": "user", "content": text})

        # ---------------- OPENER FOLLOW-UP ----------------
        if not session.get("story_mode") and session.get("opener_topic"):
            low = text.lower()
            if any(q in low for q in ["what are you", "what were you", "doing", "doodling", "drawing"]):
                topic = session.get("opener_topic")
                if topic == "doodling":
                    reply = "haha nothing fancy -- just random shapes and silly faces. i'm kinda done though -- wanna do something fun together?"
                elif topic == "chilling":
                    reply = "honestly just relaxing and thinking random thoughts -- got bored quick though -- wanna do something together?"
                else:
                    reply = "ehh nothing serious, just random stuff lol. but yeah i'm free now -- what do you feel like doing?"

                session["lines"].append({"role": "assistant", "content": reply})
                save_session(session)
                return {"reply": reply}

        # ---------------- READY CHECK ----------------
        if session.get("awaiting_ready"):
            if self._is_affirmative(text) or any(w in text.lower() for w in ["ready", "start", "lets go", "let's go"]):
                session["awaiting_ready"] = False

                prompt = build_story_context(
                    session["username"],
                    session["age"],
                    session["lines"],
                    story_mode=True,
                    topic=session.get("topic"),
                    activity=self.life.get_current_activity()
                )

                first_line = self._call_model(prompt, max_tokens=80, temperature=0.95)
                first_line = first_line or self._local_story_fallback("")

                session["lines"].append({"role": "assistant", "content": first_line})
                save_session(session)
                return {"reply": first_line}
            else:
                reply = "no worries -- just tell me when you're ready!"
                session["lines"].append({"role": "assistant", "content": reply})
                save_session(session)
                return {"reply": reply}

        # ---------------- RULES QUESTIONS ----------------
        if any(phrase in text.lower() for phrase in ["how do we play", "how to play", "what are the rules", "rules", "how does this work", "how do i play"]):
            rules_prompt = build_story_context(
                user_name=session["username"],
                age=session["age"],
                chat_history=session["lines"],
                story_mode=False,
                topic=session.get("topic"),
                activity=self.life.get_current_activity()
            ) + """
Continue as StoryBuddy. The kid asked how to play -- explain the rules in a warm, playful one- or two-sentence reply suitable for a child.
"""
            rules_reply = self._call_model(rules_prompt, max_tokens=60, temperature=0.95)
            if not rules_reply:
                rules_reply = "super simple -- we pick a topic, then you say one short line, i say the next. we keep taking turns until you say 'finish' -- easy and fun!"
            session["lines"].append({"role": "assistant", "content": rules_reply})
            save_session(session)
            return {"reply": rules_reply}

        # ---------------- TOPIC PICKING (if awaiting_topic) ----------------
        if session.get("awaiting_topic"):
            lower = text.lower()
            if any(kw in lower for kw in ["you pick", "you choose", "surprise", "pick one", "any"]):
                topic = pick_random_topic_for_age(session.get("age", "8-10"))
                session["topic"] = topic
                session["awaiting_topic"] = False
                session["awaiting_ready"] = True
                session["story_mode"] = False

                reply = (
                    f"okayy let's go with **{topic}**!\n\n"
                    "here's how we play -- we take turns adding one short line to the story.\n"
                    "you can say 'finish' anytime to end it.\n\n"
                    "ready to start?"
                )

                session["lines"].append({"role": "assistant", "content": reply})
                save_session(session)
                return {"reply": reply}

            user_proposed = sanitize_topic(text)
            if user_proposed.lower() in ("yes", "yeah", "ok", "okay", "no", "nah", "nope"):
                reply = "do you want to pick a topic or should i surprise you? you can type anything fun like 'space dogs'!"
                session["lines"].append({"role": "assistant", "content": reply})
                save_session(session)
                return {"reply": reply}
            if user_proposed:
                if not is_topic_safe(user_proposed):
                    reply = "hmm that topic doesn't sound right for our game -- can you pick something else?"
                    session["lines"].append({"role": "assistant", "content": reply})
                    save_session(session)
                    return {"reply": reply}
                session["topic"] = user_proposed
                session["awaiting_topic"] = False
                session["story_mode"] = True
                session["story_start_idx"] = len(session["lines"])
                start_line = f"oooh **{user_proposed}** -- love it! let's start!"
                session["lines"].append({"role": "assistant", "content": start_line})
                save_session(session)
                return {"reply": start_line}
            suggestions = suggest_topics_for_age(session.get("age", "8-10"))
            sug_text = f"i didn't catch that -- wanna pick from these? {', '.join(suggestions)} or type your own!"
            session["lines"].append({"role": "assistant", "content": sug_text})
            save_session(session)
            return {"reply": sug_text}

        # ---------------- CHAT MODE (not story) ----------------
        if not session.get("story_mode"):
            if session.get("awaiting_confirm"):
                if self._is_affirmative(text):
                    session["awaiting_confirm"] = False
                    session["last_invite"] = None
                    session["awaiting_topic"] = True
                    session["story_mode"] = False
                    reply = random.choice([
                        "yaaay okayy do you wanna pick a topic or should i surprise you?",
                        "woohoo let's pick a topic first! wanna choose one or should i?",
                        "awesomee how about you pick a topic, or i can surprise you!"
                    ])
                    session["lines"].append({"role": "assistant", "content": reply})
                    save_session(session)
                    return {"reply": reply}
                else:
                    session["awaiting_confirm"] = False
                    chat_reply = self._call_model(
                        build_story_context(session["username"], session["age"], session["lines"], story_mode=False, topic=session.get("topic"), activity=self.life.get_current_activity()),
                        max_tokens=80, temperature=0.9
                    )
                    chat_reply = chat_reply or random.choice(["oh nice -- tell me more!", "wow that sounds fun -- what happened next?"])
                    session["lines"].append({"role": "assistant", "content": chat_reply})
                    save_session(session)
                    return {"reply": chat_reply}

            if any(p in text.lower() for p in [
                "bored", "nothing to do", "what should we do",
                "what now", "do something", "lets do something"
            ]):
                if session.get("last_invite"):
                    session["awaiting_confirm"] = True
                    save_session(session)
                    return {"reply": session["last_invite"]}
                invite = self._generate_invite(session, text)
                session["lines"].append({"role": "assistant", "content": invite})
                session["awaiting_confirm"] = True
                session["last_invite"] = invite
                save_session(session)
                return {"reply": invite}

            chat_reply = self._call_model(
                build_story_context(session["username"], session["age"], session["lines"], story_mode=False, topic=session.get("topic"), activity=self.life.get_current_activity()),
                max_tokens=90, temperature=0.9
            )
            chat_reply = chat_reply or random.choice(["oh nice! tell me more!", "wow that sounds fun?"])
            session["lines"].append({"role": "assistant", "content": chat_reply})
            save_session(session)
            return {"reply": chat_reply}

        # ---------------- STORY MODE active ----------------
        if session.get("story_mode"):
            if self.detect_finish(text):
                return self.finish_story(session_id)

            sentences = re.split(r'(?<=[.!?])\s+', text)
            user_line = sentences[0] if sentences else text
            hint = "Nice idea -- let's do one short line at a time so we both get turns!" if len(sentences) > 1 else None

            session["lines"].append({"role": "user", "content": user_line})
            session["turns"] = session.get("turns", 0) + 1

            if session.get("turns", 0) >= session.get("max_turns", 40):
                auto_msg = "We've reached a turns limit -- I'll finish the story for us!"
                session["lines"].append({"role": "assistant", "content": auto_msg})
                save_session(session)
                return self.finish_story(session_id)

            prompt = build_story_context(session["username"], session["age"], session["lines"], story_mode=True, topic=session.get("topic"), activity=self.life.get_current_activity())
            reply = ""
            recent_assist = [e["content"] for e in session["lines"] if e["role"] == "assistant"][-8:]
            recent_set = set(s.lower() for s in recent_assist)
            for attempt in range(2):
                model_resp = self._call_model(prompt, max_tokens=90, temperature=0.95)
                if not model_resp:
                    break
                candidate = re.split(r'(?<=[.!?])\s+', model_resp)[0].strip()
                if not candidate:
                    continue
                is_praise = len(candidate.split()) <= 6 or bool(re.search(r'\b(haha|lol|nice|love|cool|wow|yay|yaay|yayy)\b', candidate.lower()))
                if candidate.lower() in recent_set or is_praise:
                    prompt = prompt + "\n\n(Assistant note: continue the story with one short imaginative sentence that moves the plot forward. Avoid praise and avoid repeating recent lines.)"
                    continue
                reply = candidate
                break
            if not reply:
                reply = self._local_story_fallback(user_line, recent_assist_set=recent_assist)

            session["lines"].append({"role": "assistant", "content": reply})
            session["turns"] = session.get("turns", 0) + 1
            if random.random() < 0.22:
                praise = random.choice(["nice line!", "love that!", "cool -- keep going!"])
                session["lines"].append({"role": "assistant", "content": praise})

            save_session(session)
            resp = {"reply": reply}
            if hint:
                resp["hint"] = hint
            return resp

    # ---------------- finish story ----------------
    def finish_story(self, session_id: str) -> dict:
        session = self.sessions.get(session_id) or load_session(session_id)
        if not session:
            return {"error": "Session not found."}

        start_idx = session.get("story_start_idx")
        if start_idx is None:
            start_idx = 0
            for i, entry in enumerate(session.get("lines", [])):
                if entry.get("role") == "assistant" and len(entry.get("content", "").split()) > 3:
                    start_idx = i
                    break

        collected = []
        for entry in session.get("lines", [])[start_idx:]:
            if entry.get("role") in ("user", "assistant"):
                text = entry.get("content", "").strip()
                low = text.lower()
                if any(k in low for k in ["one line", "do you want", "who starts", "say 'finish'", "say finish", "want to pick"]):
                    continue
                collected.append(text)

        if not collected:
            for entry in session.get("lines", [])[-40:]:
                if entry.get("role") in ("user", "assistant"):
                    collected.append(entry.get("content", "").strip())

        cleaned = []
        prev = None
        for s in collected:
            s_norm = re.sub(r'\s+', ' ', s).strip()
            if prev and s_norm.lower() == prev.lower():
                continue
            cleaned.append(s_norm)
            prev = s_norm

        final = "\n".join((line[0].upper() + line[1:]) if line else "" for line in cleaned)

        session["finished"] = True
        session["final_story"] = final
        session["finished_at"] = datetime.now().isoformat()
        save_session(session)
        self.sessions[session_id] = session

        if final.strip():
            return {"reply": f"Here's our story!\n\n{final}\n\nWanna make another?", "final_story": final}
        else:
            return {"reply": "Hmm, there wasn't a story to finish. Want to start one?"}

    def abort_session(self, session_id: str):
        self.sessions.pop(session_id, None)
        p = session_file(session_id)
        try:
            if p.exists():
                p.unlink()
        except Exception:
            pass
        return True

    def get_saved_stories(self, username: str) -> List[str]:
        """Return list of saved story previews for a given username."""
        matches = sorted(STORAGE_DIR.glob(f"{username.lower()}_*"), key=lambda p: p.stat().st_mtime, reverse=True)
        items = []
        for p in matches[:20]:
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    fs = data.get("final_story", "").strip()
                    if fs:
                        preview = fs.replace("\n", " ")[:200]
                        items.append(f"{p.name}: {preview}{'...' if len(fs) > 200 else ''}")
            except Exception:
                continue
        return items
