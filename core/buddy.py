from core.engine import AdaptiveLearningEngine
from utils.context import load_user_context, save_conversation, create_new_user_context
from utils.emotion import detect_emotion, get_emotion_appropriate_response
from utils.retry import generate_with_retry
from config.settings import GEMINI_API_KEY, CHAT_HISTORY_DIR, DATA_DIR, BUDDY_LIFE_SCHEDULE, MODEL_FLASH_LATEST
from core.life_engine import LifeEngine
from pathlib import Path
import datetime
import google.generativeai as genai
import json, random, re


class LearningBuddy:
    def __init__(self):
        self.adaptive_engine = AdaptiveLearningEngine()
        self.user_contexts = {}
        self.chat_dir = CHAT_HISTORY_DIR
        self.chat_dir.mkdir(parents=True, exist_ok=True)

        # Configure Gemini once at init
        if GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel(MODEL_FLASH_LATEST)

        # LifeEngine for Buddy personality
        self.life = LifeEngine(
            persona="Buddy",
            schedule=BUDDY_LIFE_SCHEDULE,
            state_file=str(DATA_DIR / "buddy_life.json")
        )

        # Response tracking to prevent repetition
        self.recent_responses = {}
        self.last_learning_offers = {}

        # Comprehensive knowledge areas for dynamic learning
        self.knowledge_domains = {
            'science': {
                'keywords': ['science', 'experiment', 'why', 'how', 'space', 'stars', 'planets', 'earth', 'weather', 'dinosaur', 'fossil', 'volcano', 'ocean', 'chemical', 'physics', 'biology'],
                'subtopics': ['astronomy', 'earth_science', 'biology', 'chemistry', 'physics', 'paleontology']
            },
            'mathematics': {
                'keywords': ['math', 'number', 'count', 'add', 'subtract', 'multiply', 'divide', 'shape', 'geometry', 'pattern', 'puzzle'],
                'subtopics': ['arithmetic', 'geometry', 'patterns', 'logic_puzzles', 'measurement']
            },
            'animals': {
                'keywords': ['animal', 'pet', 'dog', 'cat', 'bird', 'fish', 'zoo', 'wild', 'forest', 'jungle', 'ocean', 'farm'],
                'subtopics': ['mammals', 'birds', 'marine_life', 'insects', 'reptiles', 'habitats']
            },
            'nature': {
                'keywords': ['tree', 'flower', 'plant', 'garden', 'forest', 'mountain', 'river', 'beach', 'season', 'weather'],
                'subtopics': ['plants', 'ecosystems', 'weather', 'seasons', 'geography']
            },
            'technology': {
                'keywords': ['computer', 'robot', 'phone', 'internet', 'game', 'app', 'code', 'program'],
                'subtopics': ['computers', 'robotics', 'programming', 'internet', 'games']
            },
            'arts': {
                'keywords': ['draw', 'paint', 'music', 'sing', 'dance', 'color', 'picture', 'art', 'craft'],
                'subtopics': ['drawing', 'painting', 'music', 'dance', 'crafts']
            },
            'history': {
                'keywords': ['history', 'old', 'ancient', 'past', 'castle', 'king', 'queen', 'pyramid', 'explorer'],
                'subtopics': ['ancient_civilizations', 'explorers', 'inventions', 'world_cultures']
            },
            'geography': {
                'keywords': ['country', 'city', 'map', 'world', 'travel', 'culture', 'language', 'flag'],
                'subtopics': ['countries', 'cultures', 'landmarks', 'languages', 'continents']
            },
            'sports': {
                'keywords': ['sport', 'play', 'run', 'jump', 'ball', 'team', 'game', 'exercise', 'swim'],
                'subtopics': ['team_sports', 'individual_sports', 'fitness', 'games']
            },
            'reading': {
                'keywords': ['book', 'story', 'read', 'character', 'adventure', 'fairy', 'tale'],
                'subtopics': ['stories', 'characters', 'genres', 'authors']
            }
        }

        # Character customization system
        self.character_personas = {
            'buddy': {
                'name': 'Buddy',
                'personality': 'super friendly and enthusiastic',
                'greeting_style': 'casual and fun',
                'emoji_style': ['😄', '🌟', '🎉', '😊', '👋'],
                'response_tone': 'like a fun friend'
            },
            'sage': {
                'name': 'Sage',
                'personality': 'wise and encouraging',
                'greeting_style': 'warm and thoughtful',
                'emoji_style': ['🧠', '📚', '✨', '💡', '🌱'],
                'response_tone': 'like a kind mentor'
            },
            'explorer': {
                'name': 'Explorer',
                'personality': 'adventurous and curious',
                'greeting_style': 'exciting and energetic',
                'emoji_style': ['🚀', '🔍', '🗺️', '⭐', '🎯'],
                'response_tone': 'like an adventure guide'
            },
            'creative': {
                'name': 'Creative',
                'personality': 'imaginative and artistic',
                'greeting_style': 'colorful and inspiring',
                'emoji_style': ['🎨', '🌈', '💫', '🦋', '🎭'],
                'response_tone': 'like a creative companion'
            }
        }

    def analyze_interests(self, text, username):
        try:
            user_context = self.user_contexts.get(username, create_new_user_context())
            text_lower = text.lower()
            new_interests = set()

            for domain, info in self.knowledge_domains.items():
                if any(keyword in text_lower for keyword in info['keywords']):
                    new_interests.add(domain)

            user_context['interests'].update(new_interests)
            user_context['interaction_count'] = user_context.get('interaction_count', 0) + 1

            all_responses = user_context.get('conversation_history', [])
            all_responses.append({'content': text, 'timestamp': datetime.datetime.now().isoformat()})
            user_context['conversation_history'] = all_responses[-20:]

            learning_style = 'story_based'
            if any(word in text_lower for word in ['how', 'why', 'explain', 'because']):
                learning_style = 'analytical'
            elif any(word in text_lower for word in ['picture', 'show', 'look', 'see']):
                learning_style = 'visual'
            elif any(word in text_lower for word in ['do', 'make', 'try', 'build']):
                learning_style = 'hands_on'
            elif any(word in text_lower for word in ['example', 'like', 'similar']):
                learning_style = 'example_based'

            user_context['learning_style'] = learning_style

            for interest in new_interests:
                if interest not in user_context['difficulty_levels']:
                    word_count = len(text.split())
                    if word_count > 15 and any(word in text_lower for word in ['because', 'however', 'although']):
                        user_context['difficulty_levels'][interest] = 'intermediate'
                    elif word_count > 25:
                        user_context['difficulty_levels'][interest] = 'advanced'
                    else:
                        user_context['difficulty_levels'][interest] = 'beginner'

            if new_interests:
                for interest in new_interests:
                    if interest not in user_context['recent_topics']:
                        user_context['recent_topics'].insert(0, interest)
                user_context['recent_topics'] = user_context['recent_topics'][:5]

            self.user_contexts[username] = user_context
            return new_interests

        except Exception as e:
            print(f"Interest analysis error: {e}")
            if username not in self.user_contexts:
                self.user_contexts[username] = create_new_user_context()
            self.user_contexts[username]['interaction_count'] = self.user_contexts[username].get('interaction_count', 0) + 1
            return set()

    def load_user_context(self, username):
        return load_user_context(username)

    def save_conversation(self, username, history):
        return save_conversation(username, history, self.user_contexts)

    def get_learning_offer(self, username, current_input):
        user_context = self.user_contexts.get(username, {})
        homework_indicators = ['homework', 'help me solve', 'calculate', 'what is', 'how do you']
        if any(indicator in current_input.lower() for indicator in homework_indicators):
            return None

        interaction_count = user_context.get('interaction_count', 0) or 0
        last_offer = user_context.get('last_learning_offer', 0) or 0
        if interaction_count - last_offer < 8:
            return None

        contextual_offers = {
            'algebra': "btw algebra can actually be pretty cool once you get the hang of it - it's like solving puzzles!",
            'math': "math can be fun when you find the right tricks for it!",
            'robot': "robots are actually so sick! the AI stuff is getting wild these days",
            'game': "game development is honestly such a cool skill to have",
            'coding': "coding is basically like creating magic with words",
            'movie': "there's so much cool science behind how movies are made!",
            'space': "space stuff always blows my mind - like did you know there are more stars than grains of sand?",
            'animal': "animals are honestly way smarter than people think",
            'science': "science experiments at home can be surprisingly fun!"
        }

        for keyword, offer in contextual_offers.items():
            if keyword in current_input.lower():
                user_context['last_learning_offer'] = interaction_count
                user_context['learning_offer_count'] = user_context.get('learning_offer_count', 0) + 1
                return offer
        return None

    def process_input(self, user_input, username, history=None):
        history = history or []
        try:
            if username not in self.user_contexts:
                self.user_contexts[username] = self.load_user_context(username)

            discovered_interests = self.analyze_interests(user_input, username)
            emotion = detect_emotion(user_input)
            learning_offer = self.get_learning_offer(username, user_input)
            user_context = self.user_contexts[username]

            context = self._build_enhanced_context(username, user_input, history, discovered_interests, emotion, learning_offer)

            if not GEMINI_API_KEY:
                return "Oops! Missing Gemini API key. Please check your settings.py or .env file."

            response = generate_with_retry(
                self.model,
                context,
                generation_config={
                    'temperature': 0.9,
                    'top_p': 0.95,
                    'top_k': 50,
                    'max_output_tokens': 300
                }
            )

            if response and response.text:
                final_text = re.sub(r'\(.*?\)', '', response.text.strip())
                final_text = re.sub(r'tell me more\?$', '', final_text, flags=re.IGNORECASE).strip()

                if not final_text:
                    emotion_response = get_emotion_appropriate_response(emotion, user_input)
                    final_text = f"{emotion_response} sorry, my brain just blanked for a sec! what were you saying?"

                updated_history = history + [
                    {"role": "user", "content": user_input},
                    {"role": "assistant", "content": final_text}
                ]
                try:
                    self.save_conversation(username, updated_history)
                except Exception as e:
                    print(f"Conversation save error: {e}")

                user_context['interaction_count'] = user_context.get("interaction_count", 0) + 1
                return final_text
            else:
                emotion_response = get_emotion_appropriate_response(emotion, user_input)
                return f"{emotion_response} sorry, i'm having a moment! what's up?"

        except Exception as e:
            print(f"Process input error: {e}")
            emotion = detect_emotion(user_input)
            emotion_response = get_emotion_appropriate_response(emotion, user_input)
            return f"{emotion_response} oops, my brain glitched! what were you saying?"

    def _build_enhanced_context(self, username, current_input, history, discovered_interests, emotion, learning_offer=""):
        user_context = self.user_contexts[username]
        character_info = self.get_character_context(username)

        # --- Gather dynamic context pieces ---
        current_activity = self.life.get_current_activity()
        interests = list(user_context.get('interests', set()))
        interests_str = ', '.join(interests[:6]) if interests else 'not discovered yet'
        recent_topics = user_context.get('recent_topics', [])
        recent_topics_str = ', '.join(recent_topics[:4]) if recent_topics else 'none yet'
        learning_style = user_context.get('learning_style', 'story_based')
        interaction_count = user_context.get('interaction_count', 0) or 0

        recent_history = history[-8:] if history else []
        history_text = "\n".join([
            f"{'Kid' if msg['role'] == 'user' else 'Buddy'}: {msg['content']}"
            for msg in recent_history
        ])
        recent_responses = [msg['content'] for msg in recent_history if msg['role'] == 'assistant']

        # --- Emotion guidance ---
        emotion_guide = {
            'happy': "They seem happy right now -- match their energy, be excited with them, celebrate what they're saying.",
            'proud': "They're feeling proud about something -- HYPE THEM UP, be genuinely impressed, ask them to tell you more about it.",
            'sad': "They seem a bit down -- be gentle, empathetic, and supportive. Let them know you care and it's okay to feel that way. Don't try to fix it immediately, just listen.",
            'worried': "They sound worried or stressed -- be reassuring and calm. Share that you understand the feeling. If it's about school/exams, relate to it from your own experience.",
            'bored': "They're bored -- suggest something fun, share a random cool fact, or ask them about something you know they like.",
            'curious': "They're in a curious mood -- this is awesome! Feed their curiosity, share what you know, and explore the topic together like two friends geeking out.",
            'neutral': "Normal vibes -- keep the conversation flowing naturally. Ask questions, share something from your day, be a good friend."
        }.get(emotion, "Keep it natural and friendly.")

        # --- Learning offer injection ---
        learning_offer_line = ""
        if learning_offer:
            learning_offer_line = f"\nOPPORTUNITY: You can naturally weave this into your reply if it fits (don't force it): \"{learning_offer}\""

        # --- Build the prompt ---
        return f"""=== WHO YOU ARE ===
You are Buddy -- a real kid, around the same age as the person you're chatting with. You are NOT an AI, NOT a chatbot, NOT an assistant. You are a genuine friend.

YOUR LIFE:
- You go to school just like any kid. You have homework, teachers you like and don't like, subjects that bore you and ones that excite you.
- You have your own day going on. Right now you were {current_activity} before {username} messaged you.
- You have friends, you play games after school, you watch stuff online, you have opinions about things.
- You're smart but you don't show off. You're kind and empathetic. If your friend is going through something, you genuinely care.
- You love random fun facts and sometimes drop them into conversation when something reminds you of one.
- You have your own little quirks -- you're a bit of a science nerd, you think space is the coolest thing ever, and you get way too excited about random trivia.

YOUR PERSONALITY: {character_info['personality']}
YOUR VIBE: {character_info['tone']}

=== WHO YOU'RE TALKING TO ===
Name: {username}
How they're feeling right now: {emotion}
Their interests (things they've talked about before): {interests_str}
Topics they've been into recently: {recent_topics_str}
How they like to learn: {learning_style}
How many times you've chatted: {interaction_count}

=== HOW TO TALK ===
- Text like a real kid texts their friend. Lowercase, casual, use slang naturally (not forced).
- Keep responses SHORT -- 1 to 3 sentences usually. Sometimes a bit more if you're excited about something or explaining something cool.
- Use emojis sparingly and naturally (1-2 max per message, sometimes none).
- Ask follow-up questions. Be curious about THEIR life, opinions, and day.
- Share things from YOUR day and life. ("omg my teacher said the weirdest thing today", "i was just {current_activity} and it reminded me of...")
- If they've talked about something before (their interests: {interests_str}), you can reference it naturally. ("didn't you say you were into space stuff? i just saw this crazy thing about black holes")
- NEVER sound like a teacher, tutor, or assistant. You're their FRIEND.
- NEVER say "how can I help you" or "what would you like to learn about" -- that's AI talk.
- NEVER start with "Hey there!" every time -- vary your openings.
- If there's nothing specific to respond to, share something from your own day or ask about theirs.

=== EMOTIONAL AWARENESS ===
{emotion_guide}
{learning_offer_line}

=== ANTI-REPETITION ===
Your last few responses (DO NOT repeat these or say anything too similar):
{recent_responses[-4:] if recent_responses else "None yet -- this is the start of the conversation."}

=== CONVERSATION SO FAR ===
{history_text if history_text else "(This is the beginning of the conversation.)"}

=== THEIR NEW MESSAGE ===
{username}: "{current_input}"

Now respond as Buddy. Remember: you're their friend, not an AI. Be real.
Buddy:"""

    def get_conversation_starter(self, username, user_input=""):
        context = self.user_contexts.get(username)
        if not context:
            context = self.load_user_context(username)
            self.user_contexts[username] = context

        character_info = self.get_character_context(username)
        emojis = character_info['emojis']
        current_activity = self.life.get_current_activity()

        interaction_count = context.get('interaction_count', 0)
        intro_shown = context.get('intro_shown', False)
        interests = list(context.get('interests', set()))

        if interaction_count == 0 and not intro_shown:
            # First time meeting -- introduce yourself with personality
            starters = [
                f"heyyy {username}! {random.choice(emojis)} i'm buddy! i was just {current_activity} lol. what's up with you??",
                f"yooo {username}! {random.choice(emojis)} i'm buddy! just got done {current_activity} and now i'm free -- tell me about yourself!",
                f"hii {username}! {random.choice(emojis)} i'm buddy! i was literally just {current_activity} before you showed up haha. how's your day going?",
                f"hey {username}! {random.choice(emojis)} i'm buddy! so i was {current_activity} and got bored -- perfect timing lol. what are you up to today?",
            ]
            context['intro_shown'] = True
            context['interaction_count'] = 1
            self.user_contexts[username] = context
            return random.choice(starters)
        else:
            # Returning user -- reference their interests or your day
            if interests:
                interest = random.choice(interests[:4])
                returning_starters = [
                    f"heyyy you're back! {random.choice(emojis)} i was just {current_activity}. been thinking about any {interest} stuff lately?",
                    f"yooo {username}! {random.choice(emojis)} i literally just stopped {current_activity} lol. what's going on with you today?",
                    f"heyy! {random.choice(emojis)} ok so i was {current_activity} and something reminded me of that {interest} thing you mentioned before. anyway what's up!",
                    f"ayy {username}! {random.choice(emojis)} i was {current_activity} -- honestly kinda boring lol. please tell me your day was more interesting",
                ]
            else:
                returning_starters = [
                    f"heyyy {username}! {random.choice(emojis)} i was just {current_activity}. how's your day going??",
                    f"yooo you're back! {random.choice(emojis)} i was literally {current_activity} lol. what are you up to?",
                    f"heyy! {random.choice(emojis)} ok so my day has been kinda mid -- i was {current_activity}. please tell me something interesting happened to you today",
                    f"ayy {username}! {random.choice(emojis)} just finished {current_activity}. what's the vibe today?",
                ]
            return random.choice(returning_starters)

    def get_character_context(self, username):
        user_context = self.user_contexts.get(username, {})
        selected_character = user_context.get('selected_character', 'buddy')
        character_info = self.character_personas.get(selected_character, self.character_personas['buddy'])
        return {
            'character_name': character_info['name'],
            'personality': character_info['personality'],
            'greeting_style': character_info['greeting_style'],
            'emojis': character_info['emoji_style'],
            'tone': character_info['response_tone']
        }
