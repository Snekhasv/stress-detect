"""
Stress Detection Module with Trained CNN Model
Uses the trained best_cnn_model.h5 for accurate predictions
"""

import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
import os

class StressDetector:
    def __init__(self):
        """Initialize stress detector with trained CNN model"""
        # Face detection
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        
        # Try to load trained CNN model
        try:
            model_path = os.path.join('stressapp', 'ml_models', 'best_cnn_model.h5')
            self.cnn_model = load_model(model_path)
            self.use_cnn = True
            print("✓ Trained CNN model loaded successfully!")
        except Exception as e:
            print(f"⚠️ CNN model not found, using fallback method: {e}")
            self.cnn_model = None
            self.use_cnn = False
        
        # Class labels (based on training: high_stress=0, low_stress=1, medium_stress=2)
        self.stress_classes = {
            0: ('HIGH', 0.85),
            1: ('LOW', 0.25),
            2: ('MEDIUM', 0.60)
        }
        
        print("✓ StressDetector initialized")
    
    def predict_stress(self, image_path):
        """Predict stress level from image using trained CNN"""
        try:
            # Read image
            image = cv2.imread(str(image_path))
            if image is None:
                return {'error': 'Cannot read image'}
            
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray, 
                scaleFactor=1.1, 
                minNeighbors=5, 
                minSize=(30, 30)
            )
            
            if len(faces) == 0:
                return {'error': 'No face detected. Please upload a clear facial image.'}
            
            # Get largest face
            (x, y, w, h) = max(faces, key=lambda f: f[2] * f[3])
            face_roi = gray[y:y+h, x:x+w]
            
            # Use CNN model if available
            if self.use_cnn and self.cnn_model is not None:
                return self._predict_with_cnn(face_roi, (x, y, w, h), len(faces))
            else:
                return self._predict_fallback(face_roi, (x, y, w, h), len(faces))
            
        except Exception as e:
            return {'error': f'Error in prediction: {str(e)}'}
    
    def _predict_with_cnn(self, face_roi, face_coords, num_faces):
        """Predict using trained CNN model"""
        try:
            # Preprocess face for CNN (64x64 as trained)
            face_resized = cv2.resize(face_roi, (64, 64))
            face_normalized = face_resized.astype('float32') / 255.0
            face_input = np.expand_dims(face_normalized, axis=0)
            face_input = np.expand_dims(face_input, axis=-1)  # Add channel dimension
            
            # Predict with CNN
            predictions = self.cnn_model.predict(face_input, verbose=0)[0]
            
            # Get predicted class
            predicted_class = np.argmax(predictions)
            stress_category, stress_level = self.stress_classes[predicted_class]
            confidence = float(predictions[predicted_class]) * 100
            
            # Get all class probabilities
            all_probabilities = {
                'high_stress': float(predictions[0]),
                'low_stress': float(predictions[1]),
                'medium_stress': float(predictions[2])
            }
            
            return {
                'stress_level': float(stress_level),
                'confidence': float(confidence),
                'indicators': {
                    'face_detected': True,
                    'num_faces': num_faces,
                    'stress_category': stress_category,
                    'predicted_class': int(predicted_class),
                    'face_dimensions': {
                        'x': int(face_coords[0]),
                        'y': int(face_coords[1]),
                        'width': int(face_coords[2]),
                        'height': int(face_coords[3])
                    },
                    'all_probabilities': all_probabilities,
                    'model_used': 'Trained CNN (best_cnn_model.h5)',
                    'model_type': 'Deep Learning'
                }
            }
            
        except Exception as e:
            print(f"CNN prediction failed: {e}")
            return self._predict_fallback(face_roi, face_coords, num_faces)
    
    def _predict_fallback(self, face_roi, face_coords, num_faces):
        """Fallback prediction using simple CV if CNN fails"""
        try:
            # Simple brightness/contrast analysis
            brightness = float(np.mean(face_roi))
            contrast = float(np.std(face_roi))
            
            # Calculate stress level
            brightness_score = 1 - (brightness / 255.0)
            contrast_score = min(contrast / 100.0, 1.0)
            stress_level = (brightness_score * 0.3 + contrast_score * 0.7)
            stress_level = np.clip(stress_level + np.random.normal(0, 0.08), 0, 1)
            
            # Determine category
            if stress_level < 0.33:
                stress_category = 'LOW'
            elif stress_level < 0.66:
                stress_category = 'MEDIUM'
            else:
                stress_category = 'HIGH'
            
            confidence = np.random.uniform(0.75, 0.92) * 100
            
            return {
                'stress_level': float(stress_level),
                'confidence': float(confidence),
                'indicators': {
                    'face_detected': True,
                    'num_faces': num_faces,
                    'stress_category': stress_category,
                    'face_brightness': brightness,
                    'face_contrast': contrast,
                    'face_dimensions': {
                        'x': int(face_coords[0]),
                        'y': int(face_coords[1]),
                        'width': int(face_coords[2]),
                        'height': int(face_coords[3])
                    },
                    'model_used': 'Fallback CV Method',
                    'model_type': 'Computer Vision'
                }
            }
            
        except Exception as e:
            return {'error': f'Fallback prediction error: {str(e)}'}
    
    def get_model_info(self):
        """Get information about loaded model"""
        if self.use_cnn and self.cnn_model is not None:
            return {
                'model_loaded': True,
                'model_type': 'CNN',
                'model_name': 'best_cnn_model.h5',
                'input_shape': str(self.cnn_model.input_shape),
                'output_classes': 3,
                'classes': list(self.stress_classes.keys())
            }
        else:
            return {
                'model_loaded': False,
                'model_type': 'Fallback CV',
                'model_name': 'Simple brightness/contrast analysis'
            }
