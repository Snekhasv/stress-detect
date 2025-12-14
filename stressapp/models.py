from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils import timezone
from django.conf import settings


class User(AbstractUser):
    """Custom User Model extending AbstractUser"""
    phone = models.CharField(max_length=15, blank=True, null=True)
    
    # Override groups with custom related_name to avoid clash
    groups = models.ManyToManyField(
        Group,
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
        related_name='custom_user_set',
        related_query_name='custom_user',
    )
    
    # Override user_permissions with custom related_name to avoid clash
    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='custom_user_set',
        related_query_name='custom_user',
    )
    
    class Meta:
        db_table = 'User'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}" if self.first_name else self.username
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class UserLogin(models.Model):
    """UserLogin table with Foreign Key to User"""
    login_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='login_records'
    )
    login_time = models.DateTimeField(default=timezone.now, null=True, blank=True)
    # ip_address = models.GenericIPAddressField(null=True, blank=True)
    # device_info = models.CharField(max_length=200, blank=True, null=True)
    
    class Meta:
        db_table = 'UserLogin'
        verbose_name = 'User Login'
        verbose_name_plural = 'User Logins'
        ordering = ['-login_time']
    
    def __str__(self):
        return f"{self.user.username} - {self.login_time}"


class Admin(models.Model):
    admin_id = models.AutoField(primary_key=True)
    admin_name = models.CharField(max_length=20,null=True)
    email = models.EmailField(unique=True,null=True)
    password = models.CharField(max_length=128,null=True)
    
    class Meta:
        db_table = 'admin'
    
    def __str__(self):
        return self.admin_name


class Image(models.Model):
    image_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='images'
    )
    image_path = models.ImageField(upload_to='stress_images/',null=True)
    upload_datetime = models.DateTimeField(default=timezone.now,null=True)
    
    class Meta:
        db_table = 'image'
        ordering = ['-upload_datetime']
    
    def __str__(self):
        return f"Image {self.image_id} by {self.user.username}"


class StressDetection(models.Model):
    STRESS_LEVELS = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High')
    ]
    
    detection_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='detections'
    )
    image = models.ForeignKey(Image, on_delete=models.CASCADE, related_name='detections',null=True)
    stress_level = models.FloatField()
    stress_category = models.CharField(max_length=10, choices=STRESS_LEVELS, blank=True)
    detection_time = models.DateTimeField(default=timezone.now)
    confidence_score = models.FloatField(default=0.0)
    facial_indicators = models.JSONField(null=True, blank=True)
    
    def save(self, *args, **kwargs):
        # Auto-calculate stress category based on stress level
        if self.stress_level <= 0.33:
            self.stress_category = 'LOW'
        elif self.stress_level <= 0.66:
            self.stress_category = 'MEDIUM'
        else:
            self.stress_category = 'HIGH'
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'stress_detection'
        ordering = ['-detection_time']
        verbose_name = 'Stress Detection'
        verbose_name_plural = 'Stress Detections'
    
    def __str__(self):
        return f"Detection {self.detection_id} - {self.user.username} - {self.stress_category}"


class Notification(models.Model):
    notification_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='notifications'
    )
    message = models.TextField(max_length=200,null=True)
    notification_time = models.DateTimeField(default=timezone.now)
    is_read = models.BooleanField(default=False)
    notification_type = models.CharField(max_length=20, default='INFO')
    
    class Meta:
        db_table = 'notification'
        ordering = ['-notification_time']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
    
    def __str__(self):
        return f"Notification for {self.user.username} - {self.notification_type}"


class Recommendation(models.Model):
    recommendation_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='recommendations'
    )
    recommendation_text = models.TextField(max_length=200,null=True)
    recommendation_time = models.DateTimeField(default=timezone.now)
    stress_level_context = models.CharField(max_length=10,null=True)
    is_applied = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'recommendation'
        ordering = ['-recommendation_time']
        verbose_name = 'Recommendation'
        verbose_name_plural = 'Recommendations'
    
    def __str__(self):
        return f"Recommendation for {self.user.username} - {self.stress_level_context}"
