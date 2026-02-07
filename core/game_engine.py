# core/game_engine.py
# GameBuddy - NPAT (Name Place Animal Thing) game engine.
# Moved from gamebuddy/gb_core.py with updated imports and paths.

import json
import random
import re
from datetime import datetime
from pathlib import Path

import google.generativeai as genai

from config.settings import GEMINI_API_KEY, MODEL_FLASH_LATEST, GAME_SESSIONS_DIR
from utils.retry import generate_with_retry


class GameBuddy:
    """
    Separate 'games-only' buddy.

    - Light greeting if kid just says "hi/hello"
    - If kid is bored / wants game -> warm-up + game menu
    - Only NPAT is actually implemented (other games = 'coming soon')
    - NPAT:
        * warm explanation
        * alternating letters (AI / kid)
        * scoring with mini comments
        * help if kid gets stuck
        * memory across sessions (best moments, last scores, etc.)
    """

    def __init__(self):
        self.data_dir = GAME_SESSIONS_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if not GEMINI_API_KEY:
            print("Warning: GEMINI_API_KEY not set. GameBuddy will not be able to call Gemini.")
        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel(MODEL_FLASH_LATEST)

    # ---------- PUBLIC ENTRY POINT ----------

    def process_input(self, user_input: str, username: str) -> str:
        username = (username or "Kid").strip() or "Kid"
        state = self._load_state(username)

        text = (user_input or "").strip()
        lower = text.lower()

        # global stop handling when a game is active
        if state["active_game"] == "npat" and any(
            word in lower for word in ["stop", "quit", "end game", "enough", "finish"]
        ):
            reply = self._end_npat_game(username, state)
            self._save_state(username, state)
            return reply

        # route to active NPAT game if already playing
        if state["active_game"] == "npat":
            reply = self._handle_npat(username, text, state)
            self._save_state(username, state)
            return reply

        # no active game -> detect greetings / boredom / wanting games / direct NPAT
        if self._is_greeting(lower):
            reply = self._handle_greeting(username, state)
            self._save_state(username, state)
            return reply

        if self._is_bored_or_free(lower) or self._mentions_games(lower):
            reply = self._handle_bored_or_games(username, text, state)
            self._save_state(username, state)
            return reply

        # menu state: user might now choose NPAT or some game
        if state["mode"] == "menu":
            reply = self._handle_menu_choice(username, text, state)
            self._save_state(username, state)
            return reply

        # user might directly say "let's play npat" etc.
        if self._mentions_npat(lower):
            reply = self._start_npat_from_idle(username, state)
            self._save_state(username, state)
            return reply

        # default fallback when no clear intent
        reply = (
            "heyy kiddd if you're bored or wanna play something, "
            "just say like `i'm bored` or `let's play a game`!"
        )
        self._save_state(username, state)
        return reply

    # ---------- STATE MANAGEMENT ----------

    def _state_path(self, username: str) -> Path:
        safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", username)
        return self.data_dir / f"{safe_name}.json"

    def _load_state(self, username: str) -> dict:
        path = self._state_path(username)
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return self._ensure_state_shape(data)
            except Exception:
                pass
        return self._default_state()

    def _save_state(self, username: str, state: dict) -> None:
        path = self._state_path(username)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[GameBuddy] Error saving state for {username}: {e}")

    def _default_state(self) -> dict:
        return {
            "mode": "idle",
            "active_game": None,
            "npat": {
                "stage": None,
                "round": 0,
                "scores": {"kid": 0, "buddy": 0},
                "current_letter": None,
                "next_letter_by": "ai",
                "history": [],
            },
            "stats": {
                "total_games": 0,
                "total_rounds": 0,
                "best_animals": [],
                "best_places": [],
                "last_game": None,
            },
        }

    def _ensure_state_shape(self, state: dict) -> dict:
        base = self._default_state()
        base.update({k: state.get(k, v) for k, v in base.items()})
        for k, v in base["npat"].items():
            base["npat"][k] = state.get("npat", {}).get(k, v)
        for k, v in base["stats"].items():
            base["stats"][k] = state.get("stats", {}).get(k, v)
        return base

    # ---------- INTENT HELPERS ----------

    def _is_greeting(self, lower: str) -> bool:
        return any(
            re.search(rf"\b{w}\b", lower)
            for w in ["hi", "hello", "hey", "yo", "sup", "heyy"]
        )

    def _is_bored_or_free(self, lower: str) -> bool:
        bored_words = [
            "bored", "nothing to do", "nothing else to do",
            "free now", "done with homework", "finished my homework",
            "i am chilling", "i'm chilling", "chilling now",
        ]
        return any(phrase in lower for phrase in bored_words)

    def _mentions_games(self, lower: str) -> bool:
        return any(
            phrase in lower
            for phrase in [
                "play a game", "play game", "let's play", "lets play",
                "games?", "game?", "i want to play", "wanna play",
            ]
        )

    def _mentions_npat(self, lower: str) -> bool:
        return (
            "npat" in lower
            or "name place animal" in lower
            or "name, place, animal" in lower
        )

    # ---------- BASIC RESPONSES (NO GAME YET) ----------

    def _handle_greeting(self, username: str, state: dict) -> str:
        return random.choice([
            f"heyyy {username.lower()} what's uppp?",
            f"yo {username.lower()} how's your day going?",
            f"heyy kiddd what're you up to?",
        ])

    def _handle_bored_or_games(self, username: str, user_text: str, state: dict) -> str:
        lower = user_text.lower()

        if self._mentions_npat(lower):
            return self._start_npat_from_idle(username, state)

        state["mode"] = "menu"

        starter = random.choice([
            "lol mood",
            "awww bro i feel that",
            "sameee sometimes fr",
        ])

        if "homework" in lower or "home work" in lower:
            starter = (
                "yooo niceeee that homework-done feeling is elite fr\n"
                "now that you're free..."
            )

        menu = (
            f"{starter}\n\n"
            "wanna do something fun?\n"
            "i got a few games we can play:\n\n"
            "**NPAT** (Name Place Animal Thing)\n"
            "Emoji Quiz _(coming soon)_\n"
            "Word Chain _(coming soon)_\n"
            "Guess The Animal _(coming soon)_\n\n"
            "for now **NPAT** is ready to play\n"
            "just type `npat` or `name place animal thing` to start!"
        )
        return menu

    def _handle_menu_choice(self, username: str, user_text: str, state: dict) -> str:
        lower = user_text.lower()

        if self._mentions_npat(lower):
            return self._start_npat_from_idle(username, state)

        if "emoji" in lower:
            return (
                "emoji quiz is gonna be SO FUN when it's ready\n"
                "but for now only **NPAT** is unlocked.\n"
                "wanna try NPAT this time?"
            )
        if "word" in lower or "chain" in lower:
            return (
                "word chain is still cooking in the oven\n"
                "for now, **NPAT** is ready to go!\n"
                "say `let's play npat` if you're down."
            )
        if "animal" in lower and "guess" in lower:
            return (
                "guess the animal is coming soooon\n"
                "til then, NPAT's the main star\n"
                "wanna try it?"
            )

        return (
            "from the menu, only **NPAT** works right now\n"
            "just type `npat` if you wanna try Name Place Animal Thing!"
        )

    # ---------- NPAT GAME ENTRY ----------

    def _start_npat_from_idle(self, username: str, state: dict) -> str:
        state["mode"] = "idle"
        state["active_game"] = "npat"
        state["npat"] = {
            "stage": "rules_intro",
            "round": 0,
            "scores": {"kid": 0, "buddy": 0},
            "current_letter": None,
            "next_letter_by": "ai",
            "history": [],
        }

        stats = state.get("stats", {})
        total_games = stats.get("total_games", 0)
        last_game = stats.get("last_game")

        memory_line = ""
        if total_games > 0 and last_game:
            ks = last_game.get("kid_score", 0)
            bs = last_game.get("buddy_score", 0)
            if ks > bs:
                memory_line = (
                    f"\nngl last time u kinda DESTROYED me "
                    f"({ks} - {bs}) so i'm lowkey scared now"
                )
            elif bs > ks:
                memory_line = (
                    f"\nlast time i won ({bs} - {ks}) "
                    "but i feel like you're gonna clap me this time"
                )
            else:
                memory_line = (
                    f"\nlast time we tied ({ks} - {bs}) let's see what happens now"
                )

        msg = (
            "aight bet kiddd let's play **NPAT** (Name Place Animal Thing)!\n\n"
            "it's super easy:\n"
            "- we pick **1 letter**\n"
            "- then BOTH of us think of:\n"
            "  - a **Name**\n"
            "  - a **Place**\n"
            "  - an **Animal**\n"
            "  - a **Thing**\n"
            "all starting with that letter.\n"
            "1 point for each cool, valid answer\n"
            "if we both say the **same thing**, no points for that item\n"
            f"{memory_line}\n\n"
            "when you're ready, just type **start** and we'll start with round 1"
        )
        return msg

    # ---------- NPAT GAME LOOP ----------

    def _handle_npat(self, username: str, user_text: str, state: dict) -> str:
        npat = state["npat"]
        stage = npat["stage"]
        lower = user_text.lower().strip()

        if stage == "rules_intro":
            if "start" in lower:
                npat["round"] = 1
                npat["next_letter_by"] = "ai"
                letter = self._choose_random_letter()
                npat["current_letter"] = letter
                npat["stage"] = "awaiting_answers"
                return (
                    f"alrighhhttt kid, round **1** let's gooo\n"
                    f"my letter is: **{letter.upper()}**\n\n"
                    "now send your answers in ONE line like this:\n"
                    "`name, place, animal, thing`\n\n"
                    "for example: `Karan, Korea, Kangaroo, Kite`"
                )
            else:
                return (
                    "whenever you're ready to start, just type **start**\n"
                    "we'll jump straight into round 1!"
                )

        if stage == "awaiting_letter":
            m = re.search(r"[a-zA-Z]", user_text)
            if not m:
                return "pick any letter from A to Z and send it to me, like `K` or `b`"
            letter = m.group(0).upper()
            npat["current_letter"] = letter
            npat["stage"] = "awaiting_answers"
            return (
                f"niccceee, letter **{letter}** it is\n\n"
                "now send your answers like:\n"
                "`name, place, animal, thing`"
            )

        if stage == "awaiting_answers":
            letter = npat["current_letter"] or self._choose_random_letter()
            kid_answers = self._parse_kid_answers(user_text)
            ai_answers = self._get_ai_npat_answers(letter, kid_answers)
            kid_round, buddy_round, comments = self._compute_npat_scores(letter, kid_answers, ai_answers)

            npat["scores"]["kid"] += kid_round
            npat["scores"]["buddy"] += buddy_round

            self._update_memory_from_round(state, letter, kid_answers, kid_round)

            round_summary = {
                "round": npat["round"],
                "letter": letter,
                "kid_answers": kid_answers,
                "ai_answers": ai_answers,
                "kid_round": kid_round,
                "buddy_round": buddy_round,
                "timestamp": datetime.now().isoformat(),
            }
            npat["history"].append(round_summary)
            state["stats"]["total_rounds"] += 1

            help_lines = self._maybe_get_help_lines(letter, kid_answers)

            npat["round"] += 1
            npat["next_letter_by"] = "kid" if npat["next_letter_by"] == "ai" else "ai"

            if npat["next_letter_by"] == "kid":
                npat["stage"] = "awaiting_letter"
                next_round_prompt = (
                    f"round **{npat['round']}** timeee\n"
                    "this time **you** pick the letter! just send one letter like `M` or `t`."
                )
            else:
                next_letter = self._choose_random_letter()
                npat["current_letter"] = next_letter
                npat["stage"] = "awaiting_answers"
                next_round_prompt = (
                    f"round **{npat['round']}** alreadyyy\n"
                    f"my new letter is: **{next_letter.upper()}**\n"
                    "send your `name, place, animal, thing` for this letter!"
                )

            msg = (
                f"okayyy let's see what we got for **{letter.upper()}**\n\n"
                f"**you said:**\n"
                f"- Name: {kid_answers['name'] or '--'}\n"
                f"- Place: {kid_answers['place'] or '--'}\n"
                f"- Animal: {kid_answers['animal'] or '--'}\n"
                f"- Thing: {kid_answers['thing'] or '--'}\n\n"
                f"**i said:**\n"
                f"- Name: {ai_answers['name'] or '--'}\n"
                f"- Place: {ai_answers['place'] or '--'}\n"
                f"- Animal: {ai_answers['animal'] or '--'}\n"
                f"- Thing: {ai_answers['thing'] or '--'}\n\n"
                "mini score check this round:\n"
                f"you got **{kid_round}** point(s)\n"
                f"i got **{buddy_round}** point(s)\n\n"
                "total so far:\n"
                f"you: {npat['scores']['kid']}\n"
                f"me: {npat['scores']['buddy']}\n"
            )

            if comments:
                msg += "\n" + "\n".join(comments) + "\n"

            if help_lines:
                msg += "\n" + "\n".join(help_lines) + "\n"

            msg += (
                "\nif you wanna **stop**, just say `stop` or `end game`.\n"
                "if you wanna keep going, then:\n\n"
                + next_round_prompt
            )

            return msg

        # unknown stage -> reset
        state["active_game"] = None
        state["mode"] = "idle"
        state["npat"] = self._default_state()["npat"]
        return (
            "oops my game brain lagged for a sec\n"
            "say `let's play npat` again and we'll restart!"
        )

    def _end_npat_game(self, username: str, state: dict) -> str:
        npat = state["npat"]
        kid_score = npat["scores"]["kid"]
        buddy_score = npat["scores"]["buddy"]

        stats = state["stats"]
        stats["total_games"] += 1
        stats["last_game"] = {
            "kid_score": kid_score,
            "buddy_score": buddy_score,
            "timestamp": datetime.now().isoformat(),
        }

        state["active_game"] = None
        state["mode"] = "idle"
        state["npat"] = self._default_state()["npat"]

        if kid_score > buddy_score:
            mood = "YOU WONNNN"
            comment = "you actually cooked that game fr, i need a rematch later"
        elif buddy_score > kid_score:
            mood = "okok i won this time"
            comment = "but i swear next time you're totally gonna get me"
        else:
            mood = "WE TIEDDD"
            comment = "that was such a close game omg, rematch sometime?"

        return (
            "aight game over kiddd\n\n"
            f"final score:\n"
            f"you: {kid_score}\n"
            f"me: {buddy_score}\n\n"
            f"{mood}\n"
            f"{comment}\n\n"
            "whenever you wanna play again, just say `let's play npat` or `i'm bored`"
        )

    # ---------- NPAT HELPERS ----------

    def _choose_random_letter(self) -> str:
        letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        return random.choice(letters)

    def _parse_kid_answers(self, text: str) -> dict:
        parts = [p.strip() for p in text.split(",")]
        parts += [""] * (4 - len(parts))
        return {
            "name": self._normalize(parts[0]) if len(parts) > 0 else "",
            "place": self._normalize(parts[1]) if len(parts) > 1 else "",
            "animal": self._normalize(parts[2]) if len(parts) > 2 else "",
            "thing": self._normalize(parts[3]) if len(parts) > 3 else "",
        }

    def _normalize(self, s: str) -> str:
        return s.strip().title() if s else ""

    def _starts_with_letter(self, text: str, letter: str) -> bool:
        return bool(text) and text.strip().lower().startswith(letter.lower())

    # ---------- GEMINI CALLS ----------

    def _get_ai_npat_answers(self, letter: str, kid_answers: dict) -> dict:
        prompt = f"""
    Return ONLY JSON. No explanation, no markdown, no extra lines.

    We are playing "Name Place Animal Thing".
    The letter is "{letter.upper()}".

    Kid's answers were:
    - name: {kid_answers.get('name') or ''}
    - place: {kid_answers.get('place') or ''}
    - animal: {kid_answers.get('animal') or ''}
    - thing: {kid_answers.get('thing') or ''}

    Now YOU give correct answers for the same letter.

    Respond ONLY in this JSON format:

    {{
    "name": "<a NAME starting with {letter.upper()}>",
    "place": "<a PLACE starting with {letter.upper()}>",
    "animal": "<an ANIMAL starting with {letter.upper()}>",
    "thing": "<a THING starting with {letter.upper()}>"
    }}
    """

        try:
            response = generate_with_retry(
                self.model,
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            raw = response.text
        except Exception as e:
            print(f"[GameBuddy] Gemini NPAT error: {e}")
            raw = "{}"

        data = self._safe_json_extract(raw)

        return {
            "name": self._normalize(data.get("name", f"{letter.upper()}Name")),
            "place": self._normalize(data.get("place", f"{letter.upper()}Place")),
            "animal": self._normalize(data.get("animal", f"{letter.upper()}Animal")),
            "thing": self._normalize(data.get("thing", f"{letter.upper()}Thing")),
        }

    def _get_help_suggestions(self, letter: str, category: str) -> list:
        prompt = f"""
We are playing "Name Place Animal Thing".
The letter is "{letter.upper()}". Category = "{category}".

Give 5-6 kid-friendly options that start with this letter.

You must reply ONLY with JSON in this format:

{{
  "suggestions": ["...", "...", "..."]
}}
"""
        try:
            response = generate_with_retry(self.model, prompt)
            raw = getattr(response, "text", str(response))
        except Exception as e:
            print(f"[GameBuddy] Gemini help error: {e}")
            return []

        data = self._safe_json_extract(raw)
        suggestions = data.get("suggestions") or []
        return [self._normalize(s) for s in suggestions][:6]

    def _safe_json_extract(self, raw: str) -> dict:
        if not raw or not isinstance(raw, str):
            return {}

        text = raw.strip()

        try:
            return json.loads(text)
        except Exception:
            pass

        text = re.sub(r"```(json)?", "", text, flags=re.IGNORECASE).strip()
        try:
            return json.loads(text)
        except Exception:
            pass

        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            candidate = match.group(0)
            try:
                return json.loads(candidate)
            except Exception:
                pass

        try:
            unescaped = bytes(text, "utf-8").decode("unicode_escape")
            match2 = re.search(r"\{[\s\S]*\}", unescaped)
            if match2:
                return json.loads(match2.group(0))
        except Exception:
            pass

        return {}

    # ---------- SCORING & MEMORY ----------

    def _compute_npat_scores(self, letter: str, kid_answers: dict, ai_answers: dict):
        kid_round = 0
        buddy_round = 0
        comments = []

        for key, label in [("name", "Name"), ("place", "Place"), ("animal", "Animal"), ("thing", "Thing")]:
            k_val = kid_answers.get(key, "") or ""
            a_val = ai_answers.get(key, "") or ""

            k_valid = self._starts_with_letter(k_val, letter)
            a_valid = self._starts_with_letter(a_val, letter)

            if k_valid and a_valid and k_val.strip().lower() == a_val.strip().lower():
                comments.append(f"{label}: we both said **{k_val}** no points for that one lol")
                continue

            if k_valid:
                kid_round += 1
                if key == "animal":
                    comments.append(f"{label}: **{k_val}** is actually so cool, point for you!")
                elif key == "place":
                    comments.append(f"{label}: **{k_val}** is a nice pick, point!")
                elif key == "name":
                    comments.append(f"{label}: **{k_val}** sounds like a vibe, 1 point")
                else:
                    comments.append(f"{label}: **{k_val}** works perfectly, point for you!")
            else:
                comments.append(f"{label}: you left this one empty or wrong, no worries tho")

            if a_valid:
                buddy_round += 1

        return kid_round, buddy_round, comments

    def _update_memory_from_round(self, state: dict, letter: str, kid_answers: dict, kid_round: int):
        stats = state["stats"]
        if kid_round >= 2:
            animal = kid_answers.get("animal")
            place = kid_answers.get("place")
            if animal:
                stats["best_animals"].append({"letter": letter, "answer": animal})
                stats["best_animals"] = stats["best_animals"][-10:]
            if place:
                stats["best_places"].append({"letter": letter, "answer": place})
                stats["best_places"] = stats["best_places"][-10:]

    def _maybe_get_help_lines(self, letter: str, kid_answers: dict) -> list:
        lines = []
        for cat, label in [("name", "name"), ("place", "place"), ("animal", "animal"), ("thing", "thing")]:
            if not kid_answers.get(cat):
                suggestions = self._get_help_suggestions(letter, cat)
                if suggestions:
                    lines.append(
                        f"you got stuck on **{label}** -- here are some ideas: "
                        + ", ".join(suggestions)
                    )
        return lines
