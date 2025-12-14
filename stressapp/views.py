"""
Complete Views for Mind Plus Stress Detection System
Includes: Authentication, Dashboard, Upload, Real-time, Recommendations
No forms.py needed - Direct HTML form handling
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.hashers import check_password
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.db.models import Avg, Count
from django.utils import timezone
from django.core.files.base import ContentFile
import json
import base64

from .models import UserLogin, Image, StressDetection, Notification, Recommendation,User

# Initialize stress detector
try:
    from .ml_models.stress_detector import StressDetector
    stress_detector = StressDetector()
except Exception as e:
    print(f"WARNING: Error loading stress detector: {e}")
    stress_detector = None


# ============================================
# UTILITY FUNCTIONS
# ============================================

def get_recommendation_text(stress_category):
    """Generate recommendation based on stress level"""
    recommendations = {
        'LOW': 'Great job! Your stress levels are low. Continue with your current routine, maintain regular sleep patterns, and keep up with healthy habits. Consider light exercises and social activities.',
        'MEDIUM': 'Your stress levels are moderate. Take short breaks every hour, practice deep breathing exercises (4-7-8 technique), engage in light physical activity, ensure adequate sleep (7-9 hours), and stay hydrated throughout the day.',
        'HIGH': 'Your stress levels are elevated. IMMEDIATE ACTIONS: Take breaks from stressful activities, practice meditation or mindfulness for 10-15 minutes, consult a healthcare professional if symptoms persist, ensure adequate rest and sleep, engage in stress-relief activities you enjoy, and consider talking to a counselor or therapist.'
    }
    return recommendations.get(stress_category, 'Please maintain a healthy lifestyle and monitor your stress levels regularly.')


def create_notification_for_user(user, stress_category):
    """Create notification for stress detection"""
    messages_map = {
        'LOW': f'✅ Low stress detected. Keep up the good work!',
        'MEDIUM': f'⚠️ Moderate stress detected. Consider taking a break.',
        'HIGH': f'🔴 High stress detected! Please take immediate action.'
    }
    
    Notification.objects.create(
        user=user,
        message=messages_map.get(stress_category, 'Stress level detected'),
        notification_type='DETECTION'
    )


def get_stress_category_from_level(stress_level):
    """Convert numeric stress level to category"""
    if stress_level < 0.33:
        return 'LOW'
    elif stress_level < 0.66:
        return 'MEDIUM'
    else:
        return 'HIGH'


# ============================================
# PUBLIC PAGES
# ============================================

def home(request):
    """Home page - URL: /"""
    try:
        context = {
            # 'total_users': User.objects.count(),
            # 'total_detections': StressDetection.objects.count(),
            # 'active_users': User.objects.filter(is_active=True).count()
            'total_users': 0,
            'total_detections': 0,
            'active_users': 0
        }
    except Exception as e:
        # Fallback if there's an error
        print(f"Error in home view: {e}")
        context = {
            'total_users': 0,
            'total_detections': 0,
            'active_users': 0
        }
    
    return render(request, 'home.html', context)



# ============================================
# AUTHENTICATION
# ============================================

def register(request):
    """User registration - URL: /register/"""
    if request.user.is_authenticated:
        return redirect('stressapp:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        f_name = request.POST.get('f_name', '').strip()
        l_name = request.POST.get('l_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        
        # Validation
        if not all([username, f_name, l_name, email, password1, password2]):
            messages.error(request, 'All fields are required.')
            return render(request, 'register.html')
        
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'register.html')
        
        if len(password1) < 6:
            messages.error(request, 'Password must be at least 6 characters.')
            return render(request, 'register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'register.html')
        
        try:
            # Create user using create_user method
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=f_name,
                last_name=l_name,
                phone=phone
            )
            
            # Add phone separately
            # user.phone = phone
            user.save()
            
            print(f"✓ User created successfully: {user.username} (ID: {user.id})")
            
            messages.success(request, f'✅ Registration successful! Welcome {f_name}! Please login.')
            return redirect('stressapp:login')
            
        except Exception as e:
            print(f"❌ Registration error: {str(e)}")
            import traceback
            traceback.print_exc()
            messages.error(request, f'Registration error: {str(e)}')
    
    return render(request, 'register.html')


def user_login(request):
    """User login - URL: /login/"""
    if request.user.is_authenticated:
        return redirect('stressapp:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if not username or not password:
            messages.error(request, 'Please provide both username and password.')
            return render(request, 'login.html')
        
        try:
            user = User.objects.get(username=username)
            
            if not user.is_active:
                messages.error(request, 'Your account is inactive. Please contact support.')
                return render(request, 'login.html')
            
            if check_password(password, user.password):
                login(request, user)
                
                # Update last login
                # user.last_login = timezone.now()
                user.save(update_fields=['last_login'])
                
                messages.success(request, f'Welcome back, {user.first_name}!')
                next_url = request.GET.get('next') or request.POST.get('next') or 'stressapp:dashboard'
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid username or password.')
        except User.DoesNotExist:
            messages.error(request, 'Invalid username or password.')
        except Exception as e:
            messages.error(request, f'Login error: {str(e)}')
    
    return render(request, 'login.html')


# @login_required(login_url='stressapp:login')
def user_logout(request):
    """User logout - URL: /logout/"""
    user_name = request.user.first_name or request.user.username
    logout(request)
    messages.info(request, f'Goodbye {user_name}! You have been logged out successfully.')
    return redirect('stressapp:home')


# ============================================
# DASHBOARD
# ============================================

@login_required(login_url='stressapp:login')
def dashboard(request):
    """Dashboard - URL: /dashboard/"""
    user = request.user
    
    # Recent detections
    recent_detections = StressDetection.objects.filter(user=user).order_by('-detection_time')[:5]
    
    # Unread notifications
    notifications = Notification.objects.filter(user=user, is_read=False).order_by('-notification_time')[:5]
    
    # Recent recommendations
    recommendations = Recommendation.objects.filter(user=user).order_by('-recommendation_time')[:3]
    
    # Statistics
    total_detections = StressDetection.objects.filter(user=user).count()
    avg_stress = StressDetection.objects.filter(user=user).aggregate(Avg('stress_level'))['stress_level__avg'] or 0
    
    # Stress distribution
    stress_distribution = {
        'low': StressDetection.objects.filter(user=user, stress_category='LOW').count(),
        'medium': StressDetection.objects.filter(user=user, stress_category='MEDIUM').count(),
        'high': StressDetection.objects.filter(user=user, stress_category='HIGH').count(),
    }
    
    # Total images
    total_images = Image.objects.filter(user=user).count()
    
    context = {
        'recent_detections': recent_detections,
        'notifications': notifications,
        'recommendations': recommendations,
        'total_detections': total_detections,
        'avg_stress': round(avg_stress, 2),
        'stress_distribution': stress_distribution,
        'total_images': total_images,
        'user': user
    }
    
    return render(request, 'dashboard.html', context)


# ============================================
# IMAGE UPLOAD & DETECTION
# ============================================

@login_required(login_url='stressapp:login')
def upload_image(request):
    """Image upload and stress detection - URL: /upload/"""
    if request.method == 'POST':
        if 'image' in request.FILES:
            image_file = request.FILES['image']
            
            # Validate file type
            allowed_types = ['image/jpeg', 'image/jpg', 'image/png']
            if image_file.content_type not in allowed_types:
                messages.error(request, 'Only JPG, JPEG, and PNG images are allowed.')
                return render(request, 'upload.html')
            
            # Validate file size (5MB limit)
            if image_file.size > 5 * 1024 * 1024:
                messages.error(request, 'Image size must be less than 5MB.')
                return render(request, 'upload.html')
            
            try:
                # Save image
                image_obj = Image.objects.create(user=request.user, image_path=image_file)
                
                # Perform stress detection
                if stress_detector is not None:
                    prediction = stress_detector.predict_stress(image_obj.image_path.path)
                else:
                    prediction = {'error': 'Stress detector not initialized. Please contact support.'}
                
                if 'error' not in prediction:
                    # Create detection record
                    detection = StressDetection.objects.create(
                        user=request.user,
                        image=image_obj,
                        stress_level=prediction['stress_level'],
                        confidence_score=prediction.get('confidence', 0.0),
                        facial_indicators=prediction.get('indicators', {})
                    )
                    
                    # Create notification
                    create_notification_for_user(request.user, detection.stress_category)
                    
                    # Create recommendation
                    recommendation_text = get_recommendation_text(detection.stress_category)
                    Recommendation.objects.create(
                        user=request.user,
                        recommendation_text=recommendation_text,
                        stress_level_context=detection.stress_category
                    )
                    
                    messages.success(request, f'✅ Stress level detected: {detection.stress_category}')
                    return redirect('stressapp:detection_result', detection_id=detection.detection_id)
                else:
                    messages.error(request, f'❌ {prediction["error"]}')
                    image_obj.delete()  # Remove failed image
                    
            except Exception as e:
                messages.error(request, f'Error processing image: {str(e)}')
        else:
            messages.error(request, 'Please select an image file.')
    
    return render(request, 'upload.html')


@login_required(login_url='stressapp:login')
def detection_result(request, detection_id):
    """View detection result - URL: /detection/<id>/"""
    detection = get_object_or_404(StressDetection, detection_id=detection_id, user=request.user)
    print("detection",detection)
    # Get related recommendations
    recommendations = Recommendation.objects.filter(
        user=request.user,
        stress_level_context=detection.stress_category
    ).order_by('-recommendation_time')[:3]
    
    context = {
        'detection': detection,
        'recommendations': recommendations
    }
    
    return render(request, 'detection_result.html', context)


# ============================================
# STRESS HISTORY
# ============================================

@login_required(login_url='stressapp:login')
def stress_history(request):
    """View stress detection history - URL: /history/"""
    detections = StressDetection.objects.filter(user=request.user).order_by('-detection_time')
    print("detections",request.user,detections)
    # Prepare data for chart (last 30 detections)
    recent_detections = detections[:30]
    dates = [d.detection_time.strftime('%Y-%m-%d %H:%M') for d in recent_detections][::-1]
    stress_levels = [float(d.stress_level) for d in recent_detections][::-1]
    categories = [d.stress_category for d in recent_detections][::-1]
    
    context = {
        'detections': detections,
        'chart_dates': json.dumps(dates),
        'chart_stress_levels': json.dumps(stress_levels),
        'chart_categories': json.dumps(categories),
        'total_detections': detections.count()
    }
    
    return render(request, 'history.html', context)


# ============================================
# REAL-TIME DETECTION
# ============================================

@login_required(login_url='stressapp:login')
def real_time_detection(request):
    """Real-time webcam detection page - URL: /realtime/"""
    return render(request, 'realtime.html')


@csrf_exempt
@login_required(login_url='stressapp:login')
def process_webcam_image(request):
    """
    AJAX endpoint for processing webcam images
    FIXED: Works with custom UserLogin model (user_id field)
    """
    if request.method == 'POST':
        try:
            # Get image data from POST
            image_data = request.POST.get('image')
            save_to_db = request.POST.get('save', 'false').lower() == 'true'
            
            if not image_data:
                return JsonResponse({
                    'success': False, 
                    'error': 'No image data provided'
                })
            
            # Decode base64 image
            try:
                format, imgstr = image_data.split(';base64,')
                ext = format.split('/')[-1]
            except Exception as e:
                return JsonResponse({
                    'success': False, 
                    'error': f'Invalid image format: {str(e)}'
                })
            
            # Get user_id correctly from UserLogin model
            user = request.user
            print(user)
            print(user.id)
            
            user_id = user.id  
            
            # Create filename with user_id
            timestamp = timezone.now().timestamp()
            filename = f'webcam_{user_id}_{int(timestamp)}.{ext}'
            
            print(f"📸 Processing webcam image for user: {user.username} (ID: {user_id})")
            
            # Decode base64 to bytes
            try:
                img_data = base64.b64decode(imgstr)
            except Exception as e:
                return JsonResponse({
                    'success': False, 
                    'error': f'Failed to decode image: {str(e)}'
                })
            
            # Create ContentFile for Django
            image_file = ContentFile(img_data, name=filename)
            
            # Save to database (automatically saves to media/stress_images/)
            image_obj = Image.objects.create(
                user=user,
                image_path=image_file
            )
            
            print(f"✓ Image saved: {image_obj.image_path.path}")
            print(f"✓ Image URL: {image_obj.image_path.url}")
            
            try:
                # Perform stress detection
                if stress_detector is not None:
                    prediction = stress_detector.predict_stress(image_obj.image_path.path)
                else:
                    image_obj.delete()
                    return JsonResponse({
                        'success': False,
                        'error': 'Stress detector not initialized'
                    })
                
                if 'error' not in prediction:
                    stress_level = prediction['stress_level']
                    stress_category = get_stress_category_from_level(stress_level)
                    confidence = prediction.get('confidence', 0.0)
                    
                    print(f"✓ Detection: {stress_category} (Level: {stress_level:.2f}, Confidence: {confidence:.2f}%)")
                    
                    # Only save detection to DB if requested
                    if save_to_db:
                        detection = StressDetection.objects.create(
                            user=user,
                            image=image_obj,
                            stress_level=stress_level,
                            confidence_score=confidence,
                            facial_indicators=prediction.get('indicators', {})
                        )
                        
                        print(f"✓ Detection saved: ID {detection.detection_id}")
                        
                        # Create notification
                        create_notification_for_user(user, stress_category)
                        
                        # Create recommendation
                        recommendation_text = get_recommendation_text(stress_category)
                        Recommendation.objects.create(
                            user=user,
                            recommendation_text=recommendation_text,
                            stress_level_context=stress_category
                        )
                        
                        response_data = {
                            'success': True,
                            'stress_level': stress_category,
                            'stress_value': float(stress_level),
                            'confidence': float(confidence),
                            'detection_id': detection.detection_id,
                            'image_url': image_obj.image_path.url,
                            'saved': True
                        }
                    else:
                        # Just return results without saving detection
                        response_data = {
                            'success': True,
                            'stress_level': stress_category,
                            'stress_value': float(stress_level),
                            'confidence': float(confidence),
                            'image_url': image_obj.image_path.url,
                            'saved': False
                        }
                    
                    return JsonResponse(response_data)
                    
                else:
                    # Detection failed - delete image
                    print(f"❌ Detection error: {prediction['error']}")
                    image_obj.delete()
                    return JsonResponse({
                        'success': False, 
                        'error': prediction['error']
                    })
                    
            except Exception as e:
                # Detection failed - delete image
                print(f"❌ Detection exception: {str(e)}")
                import traceback
                traceback.print_exc()
                image_obj.delete()
                return JsonResponse({
                    'success': False,
                    'error': f'Detection error: {str(e)}'
                })
                
        except Exception as e:
            print(f"❌ Processing error: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'error': f'Processing error: {str(e)}'
            })
    
    return JsonResponse({
        'success': False, 
        'error': 'Invalid request method'
    })


# ============================================
# RECOMMENDATIONS
# ============================================

@login_required(login_url='stressapp:login')
def recommendations_view(request):
    """View all recommendations - URL: /recommendations/"""
    recommendations = Recommendation.objects.filter(user=request.user).order_by('-recommendation_time')
    print("recommendations",recommendations)
    context = {
        'recommendations': recommendations,
        'total_recommendations': recommendations.count(),
        'applied_recommendations': recommendations.filter(is_applied=True).count()
    }
    
    return render(request, 'recommendations.html', context)


@login_required(login_url='stressapp:login')
def mark_recommendation_applied(request, recommendation_id):
    """Mark recommendation as applied - URL: /recommendation/<id>/apply/"""
    if request.method == 'POST':
        recommendation = get_object_or_404(
            Recommendation,
            recommendation_id=recommendation_id,
            user=request.user
        )
        recommendation.is_applied = True
        recommendation.save(update_fields=['is_applied'])
        messages.success(request, '✅ Recommendation marked as applied!')
    
    return redirect('stressapp:recommendations')


# ============================================
# NOTIFICATIONS
# ============================================

@login_required(login_url='stressapp:login')
def notifications_view(request):
    """View all notifications - URL: /notifications/"""
    notifications = Notification.objects.filter(user=request.user).order_by('-notification_time')
    
    # Mark all as read
    unread_count = notifications.filter(is_read=False).count()
    notifications.filter(is_read=False).update(is_read=True)
    
    context = {
        'notifications': notifications,
        'total_notifications': notifications.count(),
        'unread_count': unread_count
    }
    
    return render(request, 'notifications.html', context)


# ============================================
# PROFILE
# ============================================

@login_required(login_url='stressapp:login')
def profile_view(request):
    """View and update user profile - URL: /profile/"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('f_name', '').strip()
        user.last_name = request.POST.get('l_name', '').strip()
        user.email = request.POST.get('email', '').strip()
        user.phone = request.POST.get('phone', '').strip()
        
        if not all([user.first_name, user.last_name, user.email]):
            messages.error(request, 'First name, last name, and email are required.')
            return render(request, 'profile.html')
        
        try:
            user.save()
            messages.success(request, '✅ Profile updated successfully!')
            return redirect('stressapp:profile')
        except Exception as e:
            messages.error(request, f'Error updating profile: {str(e)}')
    
    context = {
        'user': request.user
    }
    
    return render(request, 'profile.html', context)


# ============================================
# ABOUT & CONTACT
# ============================================

def about(request):
    """About page - URL: /about/"""
    return render(request, 'about.html')


def contact(request):
    """Contact page - URL: /contact/"""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()
        
        if all([name, email, subject, message]):
            # Here you can add email sending logic or save to database
            messages.success(request, 'Thank you for contacting us! We will get back to you soon.')
            return redirect('stressapp:contact')
        else:
            messages.error(request, 'All fields are required.')
    
    return render(request, 'contact.html')


# ============================================
# API ENDPOINTS (Optional)
# ============================================

@csrf_exempt
def api_detect_stress(request):
    """API endpoint for stress detection"""
    if request.method == 'POST':
        try:
            if 'image' in request.FILES:
                image_file = request.FILES['image']
                
                # Create temporary image
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
                    for chunk in image_file.chunks():
                        tmp_file.write(chunk)
                    tmp_file_path = tmp_file.name
                
                # Detect stress
                if stress_detector:
                    prediction = stress_detector.predict_stress(tmp_file_path)
                    
                    # Clean up
                    import os
                    os.remove(tmp_file_path)
                    
                    if 'error' not in prediction:
                        return JsonResponse({
                            'success': True,
                            'stress_level': get_stress_category_from_level(prediction['stress_level']),
                            'stress_value': prediction['stress_level'],
                            'confidence': prediction.get('confidence', 0),
                            'indicators': prediction.get('indicators', {})
                        })
                    else:
                        return JsonResponse({'success': False, 'error': prediction['error']})
                else:
                    return JsonResponse({'success': False, 'error': 'Detector not available'})
            else:
                return JsonResponse({'success': False, 'error': 'No image provided'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})
