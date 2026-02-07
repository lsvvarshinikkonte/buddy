from datetime import datetime, timedelta
import random

class AdaptiveLearningEngine:
    def __init__(self):
        # Learning difficulty levels
        self.difficulty_levels = {
            'beginner': {'name': 'Explorer', 'complexity': 1, 'vocabulary_level': 'simple'},
            'intermediate': {'name': 'Discoverer', 'complexity': 2, 'vocabulary_level': 'moderate'},
            'advanced': {'name': 'Scholar', 'complexity': 3, 'vocabulary_level': 'complex'}
        }
        
        # Learning style indicators
        self.learning_styles = {
            'visual': {'indicators': ['picture', 'show me', 'what does it look like', 'color', 'shape'], 'weight': 0},
            'story_based': {'indicators': ['story', 'tell me about', 'what happened', 'adventure'], 'weight': 0},
            'analytical': {'indicators': ['how', 'why', 'explain', 'because', 'reason'], 'weight': 0},
            'example_based': {'indicators': ['like what', 'for example', 'such as', 'similar to'], 'weight': 0},
            'hands_on': {'indicators': ['do', 'make', 'build', 'try', 'practice'], 'weight': 0}
        }
        
        # Learning paths for each domain
        self.learning_paths = {
            'science': {
                'beginner': ['basic_observations', 'simple_experiments', 'nature_exploration'],
                'intermediate': ['scientific_method', 'hypotheses', 'complex_experiments'],
                'advanced': ['advanced_theories', 'research_methods', 'scientific_analysis']
            },
            'mathematics': {
                'beginner': ['counting', 'basic_shapes', 'simple_patterns'],
                'intermediate': ['multiplication', 'fractions', 'geometry'],
                'advanced': ['algebra_basics', 'complex_geometry', 'problem_solving']
            },
            'animals': {
                'beginner': ['pet_care', 'animal_sounds', 'basic_habitats'],
                'intermediate': ['animal_behavior', 'ecosystems', 'adaptation'],
                'advanced': ['evolution', 'conservation', 'animal_research']
            },
            'nature': {
                'beginner': ['plants_around_us', 'weather_basics', 'seasons'],
                'intermediate': ['plant_growth', 'water_cycle', 'climate'],
                'advanced': ['ecosystems', 'environmental_science', 'conservation']
            }
        }
        
        # Spaced repetition intervals (in days)
        self.repetition_intervals = [1, 3, 7, 14, 30, 60]

    def assess_knowledge_level(self, user_responses, topic):
        """Assess user's knowledge level based on their responses"""
        complexity_score = 0
        total_responses = len(user_responses)
        
        if total_responses == 0:
            return 'beginner'
        
        for response in user_responses[-10:]:  # Look at last 10 responses
            content = response.get('content', '').lower()
            
            # Check vocabulary complexity
            advanced_words = ['because', 'therefore', 'however', 'although', 'analyze', 'compare', 'complex']
            intermediate_words = ['different', 'similar', 'explain', 'understand', 'interesting']
            
            if any(word in content for word in advanced_words):
                complexity_score += 3
            elif any(word in content for word in intermediate_words):
                complexity_score += 2
            else:
                complexity_score += 1
        
        avg_complexity = complexity_score / total_responses
        
        if avg_complexity >= 2.5:
            return 'advanced'
        elif avg_complexity >= 1.5:
            return 'intermediate'
        else:
            return 'beginner'

    def detect_learning_style(self, user_responses):
        """Detect user's preferred learning style"""
        style_scores = {style: 0 for style in self.learning_styles}
        
        for response in user_responses[-20:]:  # Analyze last 20 responses
            content = response.get('content', '').lower()
            
            for style, data in self.learning_styles.items():
                for indicator in data['indicators']:
                    if indicator in content:
                        style_scores[style] += 1
        
        # Return the dominant learning style
        if max(style_scores.values()) == 0:
            return 'story_based'  # Default for kids
        
        return max(style_scores, key=style_scores.get)

    def generate_quiz_question(self, topic, difficulty_level, learning_style):
        """Generate a quiz question based on topic, difficulty, and learning style"""
        try:
            quiz_templates = {
                'beginner': {
                    'visual': "Can you describe what a {topic} looks like?",
                    'story_based': "Tell me a short story about a {topic}",
                    'analytical': "What do you know about {topic}?",
                    'example_based': "Can you give me an example of a {topic}?",
                    'hands_on': "If you could touch or play with a {topic}, what would you do?"
                },
                'intermediate': {
                    'visual': "How would you draw or explain the parts of a {topic}?",
                    'story_based': "What adventure might involve a {topic}?",
                    'analytical': "Why do you think {topic} works the way it does?",
                    'example_based': "How is a {topic} similar to or different from other things?",
                    'hands_on': "What experiment could we do to learn more about {topic}?"
                },
                'advanced': {
                    'visual': "Can you explain the complex structure or process of {topic}?",
                    'story_based': "Create a detailed scenario involving {topic}",
                    'analytical': "Analyze the relationship between {topic} and its environment",
                    'example_based': "Compare and contrast {topic} with related concepts",
                    'hands_on': "Design a research project to investigate {topic}"
                }
            }
            
            template = quiz_templates.get(difficulty_level, {}).get(learning_style, 
                       quiz_templates['beginner']['story_based'])
            
            return template.format(topic=topic)
        except Exception as e:
            print(f"Quiz generation error: {e}")
            return f"Tell me what you know about {topic}!"

    def get_next_learning_step(self, topic, current_level, mastery_score):
        """Determine the next step in the learning path"""
        try:
            path = self.learning_paths.get(topic, {})
            current_path = path.get(current_level, [])
            
            if mastery_score >= 0.8 and current_level != 'advanced':
                # Move to next difficulty level
                next_level = 'intermediate' if current_level == 'beginner' else 'advanced'
                return next_level, path.get(next_level, [])[0] if path.get(next_level) else current_path[0] if current_path else 'basic_concepts'
            elif mastery_score < 0.6:
                # Stay at current level, different subtopic
                return current_level, random.choice(current_path) if current_path else 'basic_concepts'
            else:
                # Progress within current level
                return current_level, random.choice(current_path) if current_path else 'basic_concepts'
        except Exception as e:
            print(f"Learning step error: {e}")
            return current_level, 'basic_concepts'

    def calculate_spaced_repetition(self, topic, success_count):
        """Calculate when to revisit a topic based on spaced repetition"""
        interval_index = min(success_count, len(self.repetition_intervals) - 1)
        days_to_wait = self.repetition_intervals[interval_index]
        next_review = datetime.now() + timedelta(days=days_to_wait)
        return next_review
