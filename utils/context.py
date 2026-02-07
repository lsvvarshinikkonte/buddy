
import json
from pathlib import Path
from datetime import datetime

from config.settings import CHAT_HISTORY_DIR

chat_dir = CHAT_HISTORY_DIR
chat_dir.mkdir(parents=True, exist_ok=True)

def save_conversation(username, conversation, user_contexts):
    filename = chat_dir / f"{username}_conversations.json"
    try:
        if filename.exists():
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            data = {"conversations": [], "user_profile": {}, "adaptive_data": {}}
        
        session = {
            "timestamp": datetime.now().isoformat(),
            "messages": conversation,
            "interests_discovered": list(user_contexts.get(username, {}).get('interests', set())),
            "learning_topics": user_contexts.get(username, {}).get('learning_topics', [])
        }
        data["conversations"].append(session)
        
        if username in user_contexts:
            context = user_contexts[username].copy()
            context["interests"] = list(context.get("interests", set()))
            data["user_profile"] = context
            data["adaptive_data"] = {
                "difficulty_levels": context.get("difficulty_levels", {}),
                "learning_style": context.get("learning_style", "story_based"),
                "mastery_scores": context.get("mastery_scores", {}),
                "review_schedule": context.get("review_schedule", {}),
                "quiz_history": context.get("quiz_history", [])
            }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    except Exception as e:
        print(f"Error saving conversation: {e}")

def load_user_context(username):
    filename = chat_dir / f"{username}_conversations.json"
    if filename.exists():
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if "user_profile" in data:
                    profile = data["user_profile"]
                    if "interests" in profile:
                        profile["interests"] = set(profile["interests"])
                    if "adaptive_data" in data:
                        profile.update(data["adaptive_data"])
                    return profile
        except Exception as e:
            print(f"Error loading user context: {e}")
    return create_new_user_context()

def create_new_user_context():
        """Create a new user context with adaptive learning features"""
        return {
            'interests': set(),
            'learning_topics': [],
            'interaction_count': 0,
            'knowledge_level': {},
            'recent_topics': [],
            'questions_asked': [],
            'learning_progress': {},
            'difficulty_levels': {},  # Per topic difficulty levels
            'learning_style': 'story_based',  # Detected learning style
            'mastery_scores': {},  # Topic mastery tracking
            'review_schedule': {},  # Spaced repetition schedule
            'quiz_history': [],  # History of quiz interactions
            'quiz_mode': False,  # Whether currently in quiz mode
            'current_quiz_topic': None,
            'conversation_history': [],  # Store conversation for analysis
            'last_quiz_interaction': 0,  # Track when last quiz happened
            'quiz_success_count': {},  # Track quiz success for spaced repetition
            'selected_character': 'buddy',
            'intro_shown': False,
            'last_learning_offer': 0,
            'learning_offer_count': 0,
            'recent_response_patterns': []  # Track response patterns to avoid repetition
        }
