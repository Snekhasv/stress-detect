from django.contrib import admin
from .models import UserLogin, Admin, Image, StressDetection, Notification, Recommendation,User

# Simple registration - no fancy features
admin.site.register(UserLogin)
admin.site.register(User)

admin.site.register(Admin)
admin.site.register(Image)
admin.site.register(StressDetection)
admin.site.register(Notification)
admin.site.register(Recommendation)

# Customize admin site
admin.site.site_header = 'Mind Plus Stress Detection System'
admin.site.site_title = 'Mind Plus Admin'
admin.site.index_title = 'Admin Dashboard'
