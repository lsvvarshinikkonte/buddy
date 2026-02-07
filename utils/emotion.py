import random

def detect_emotion(text):
    """Enhanced emotion detection"""
    text_lower = text.lower()
    
    # Positive emotions
    if any(word in text_lower for word in ['happy', 'excited', 'awesome', 'great', 'love', 'amazing', 'fun', 'yay', 'wow']):
        return 'happy'
    
    # Achievement/pride
    if any(phrase in text_lower for phrase in ['got full marks', 'won', 'first place', 'highest', 'aced', 'perfect score', 'a+', 'full marks']):
        return 'proud'
    
    # Sad/upset
    if any(word in text_lower for word in ['sad', 'cry', 'upset', 'hurt', 'bad day', 'tired', 'lonely']):
        return 'sad'
    
    # Worried/stressed
    if any(word in text_lower for word in ['worried', 'scared', 'nervous', 'stressed', 'afraid', 'anxious', 'exam']):
        return 'worried'
    
    # Bored
    if any(word in text_lower for word in ['bored', 'boring', 'nothing to do', 'dull']):
        return 'bored'
    
    # Curious/questioning
    if any(word in text_lower for word in ['why', 'how', 'what', 'when', 'where', 'curious', 'wonder']):
        return 'curious'
    
    return 'neutral'

def get_emotion_appropriate_response( emotion, user_input):
    """Get emotion-appropriate response starters with variety"""
    
    responses = {
        'happy': [
            "that's awesome!", "love that energy!", "yay! that sounds amazing!", 
            "your happiness is contagious!", "nice!", "sweet!", "that's so cool!"
        ],
        'proud': [
            "YOOO that's incredible! 🔥", "you absolute legend!", "no way!! that's AMAZING!",
            "STOPPP you did WHAT?!", "dude that's insane!", "you killed it!"
        ],
        'sad': [
            "aww, i'm sorry you're feeling down", "sending you virtual hugs",
            "that sounds really tough", "i'm here for you", "aw that sucks"
        ],
        'worried': [
            "hey, it's okay to feel worried sometimes", "aw that sounds stressful",
            "you're gonna do great though!", "exam stress is the worst, but you got this!",
            "i feel you on that"
        ],
        'bored': [
            "oof, the boredom is real!", "same energy tbh", "wanna shake things up a bit?",
            "let's find something fun to do!", "mood!", "the struggle is real"
        ],
        'curious': [
            "ooh great question!", "love your curiosity!", "that's such an interesting thing to wonder about!",
            "your brain is doing some serious thinking!", "hmm good point!", "interesting!"
        ],
        'neutral': [
            "hey!", "yo!", "what's up!", "heyy!", "nice!", "cool!", "for real!", 
            "right on!", "gotcha!", "fair enough!", "i hear you!", "totally!"
        ]
    }
    
    return random.choice(responses.get(emotion, responses['neutral']))