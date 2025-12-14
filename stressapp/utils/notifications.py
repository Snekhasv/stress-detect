from ..models import Notification

def create_notification(user, stress_category):
    messages = {
        'LOW': ('Low stress levels detected. Great job!', 'SUCCESS'),
        'MEDIUM': ('Moderate stress. Consider taking a break.', 'WARNING'),
        'HIGH': ('High stress detected! Take immediate action.', 'DANGER')
    }
    
    message, notif_type = messages.get(stress_category, ('Analysis completed.', 'INFO'))
    
    Notification.objects.create(
        user=user,
        message=message,
        notification_type=notif_type
    )
