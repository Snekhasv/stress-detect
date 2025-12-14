from django.urls import path
from . import views

app_name = 'stressapp'

urlpatterns = [
    # Public pages
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    
    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Stress Detection
    path('upload/', views.upload_image, name='upload'),
    path('detection/<int:detection_id>/', views.detection_result, name='detection_result'),
    path('history/', views.stress_history, name='history'),
    
    # Real-time Detection
    path('realtime/', views.real_time_detection, name='realtime'),
    path('process-webcam/', views.process_webcam_image, name='process_webcam'),
    
    # Recommendations
    path('recommendations/', views.recommendations_view, name='recommendations'),
    path('recommendation/<int:recommendation_id>/apply/', views.mark_recommendation_applied, name='mark_recommendation_applied'),
    
    # Notifications & Profile
    path('notifications/', views.notifications_view, name='notifications'),
    path('profile/', views.profile_view, name='profile'),
    
    # API (Optional)
    path('api/detect/', views.api_detect_stress, name='api_detect'),
]
