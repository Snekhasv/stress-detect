import random

def get_recommendation(stress_category):
    recommendations = {
        'LOW': ['Great! Keep up the good work.', 'Continue your healthy routine.'],
        'MEDIUM': ['Take a 5-minute break.', 'Practice deep breathing.', 'Go for a short walk.'],
        'HIGH': ['Take immediate break.', 'Practice meditation.', 'Talk to someone.', 'Consider professional help.']
    }
    return random.choice(recommendations.get(stress_category, ['Practice stress management.']))
