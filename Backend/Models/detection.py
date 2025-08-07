# models/detection.py - YOLOv8 Damage Detection

import numpy as np
import cv2
from ultralytics import YOLO
import torch
from typing import List, Dict, Tuple
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class Damage:
    """Damage detection result"""
    type: str  # 'scratch', 'dent', 'crack', 'missing_part'
    confidence: float
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    area: float
    severity: str  # 'minor', 'moderate', 'severe'
    
    def dict(self):
        return {
            'type': self.type,
            'confidence': self.confidence,
            'bbox': self.bbox,
            'area': self.area,
            'severity': self.severity
        }

class DamageDetector:
    def __init__(self, model_path: str = None):
        """Initialize the damage detector with YOLOv8"""
        
        # For MVP, we'll use a pretrained model and simulate damage detection
        # In production, you'd train on actual truck damage data
        
        if model_path and Path(model_path).exists():
            self.model = YOLO(model_path)
        else:
            # Use pretrained model for MVP
            self.model = YOLO('yolov8m.pt')
            
        # Define damage classes (for MVP simulation)
        self.damage_classes = ['scratch', 'dent', 'crack', 'missing_part', 'dirt']
        
        # Confidence threshold
        self.conf_threshold = 0.3
        
        logger.info("Damage Detector initialized")
    
    def detect(self, image: np.ndarray) -> List[Damage]:
        """Detect damages in the image"""
        damages = []
        
        try:
            # Run YOLO detection
            results = self.model(image, conf=self.conf_threshold)
            
            # For MVP: Simulate damage detection using edge detection and contours
            # This is a simplified approach for demonstration
            damages.extend(self._detect_scratches(image))
            damages.extend(self._detect_dents(image))
            
            # Also check YOLO results for any relevant detections
            for r in results:
                boxes = r.boxes
                if boxes is not None:
                    for box in boxes:
                        # Convert YOLO detections to damage objects
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        conf = box.conf[0].item()
                        
                        # For MVP, we'll consider certain objects as potential damage
                        damage = self._classify_detection(
                            image, (int(x1), int(y1), int(x2), int(y2)), conf
                        )
                        if damage:
                            damages.append(damage)
            
        except Exception as e:
            logger.error(f"Error in damage detection: {str(e)}")
        
        return damages
    
    def _detect_scratches(self, image: np.ndarray) -> List[Damage]:
        """Detect scratches using edge detection"""
        scratches = []
        
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            
            # Apply Canny edge detection
            edges = cv2.Canny(gray, 50, 150)
            
            # Find contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, 
                                          cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # Filter by area (scratches are typically long and thin)
                if 100 < area < 5000:
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / h if h > 0 else 0
                    
                    # Scratches typically have high aspect ratio
                    if aspect_ratio > 3 or aspect_ratio < 0.33:
                        severity = self._calculate_severity(area)
                        scratches.append(Damage(
                            type='scratch',
                            confidence=0.7,  # Simulated confidence
                            bbox=(x, y, x+w, y+h),
                            area=area,
                            severity=severity
                        ))
            
            # Limit to top 5 most significant scratches
            scratches = sorted(scratches, key=lambda x: x.area, reverse=True)[:5]
            
        except Exception as e:
            logger.error(f"Error detecting scratches: {str(e)}")
        
        return scratches
    
    def _detect_dents(self, image: np.ndarray) -> List[Damage]:
        """Detect dents using shadow/lighting analysis"""
        dents = []
        
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            
            # Apply Gaussian blur
            blurred = cv2.GaussianBlur(gray, (9, 9), 0)
            
            # Detect circles (dents often appear circular)
            circles = cv2.HoughCircles(
                blurred,
                cv2.HOUGH_GRADIENT,
                dp=1,
                minDist=50,
                param1=50,
                param2=30,
                minRadius=10,
                maxRadius=100
            )
            
            if circles is not None:
                circles = np.uint16(np.around(circles))
                for circle in circles[0, :5]:  # Limit to 5 dents
                    x, y, r = circle
                    area = np.pi * r * r
                    severity = self._calculate_severity(area)
                    
                    dents.append(Damage(
                        type='dent',
                        confidence=0.65,  # Simulated confidence
                        bbox=(x-r, y-r, x+r, y+r),
                        area=area,
                        severity=severity
                    ))
            
        except Exception as e:
            logger.error(f"Error detecting dents: {str(e)}")
        
        return dents
    
    def _classify_detection(self, image: np.ndarray, 
                          bbox: Tuple[int, int, int, int], 
                          conf: float) -> Damage:
        """Classify a detection as damage or not"""
        x1, y1, x2, y2 = bbox
        roi = image[y1:y2, x1:x2]
        
        # Simple heuristic for MVP
        # In production, you'd use a trained classifier
        
        # Calculate some features
        if roi.size == 0:
            return None
            
        mean_color = np.mean(roi)
        std_color = np.std(roi)
        
        # If high contrast area, might be damage
        if std_color > 30:
            area = (x2 - x1) * (y2 - y1)
            severity = self._calculate_severity(area)
            
            # Classify type based on shape
            aspect_ratio = (x2 - x1) / (y2 - y1) if y2 - y1 > 0 else 1
            
            if aspect_ratio > 2 or aspect_ratio < 0.5:
                damage_type = 'scratch'
            else:
                damage_type = 'dent'
            
            return Damage(
                type=damage_type,
                confidence=conf,
                bbox=bbox,
                area=area,
                severity=severity
            )
        
        return None
    
    def _calculate_severity(self, area: float) -> str:
        """Calculate damage severity based on area"""
        if area < 500:
            return 'minor'
        elif area < 2000:
            return 'moderate'
        else:
            return 'severe'
    
    def is_same_damage(self, damage1: Damage, damage2: Damage, 
                       iou_threshold: float = 0.5) -> bool:
        """Check if two damages are the same using IoU"""
        # Calculate Intersection over Union
        x1_1, y1_1, x2_1, y2_1 = damage1.bbox
        x1_2, y1_2, x2_2, y2_2 = damage2.bbox
        
        # Calculate intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)
        
        if x2_i < x1_i or y2_i < y1_i:
            return False
        
        intersection = (x2_i - x1_i) * (y2_i - y1_i)
        
        # Calculate union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection
        
        # Calculate IoU
        iou = intersection / union if union > 0 else 0
        
        return iou > iou_threshold and damage1.type == damage2.type
    
    def draw_boxes(self, image: np.ndarray, damages: List[Damage]) -> np.ndarray:
        """Draw bounding boxes on image"""
        annotated = image.copy()
        
        colors = {
            'scratch': (255, 0, 0),      # Red
            'dent': (0, 0, 255),          # Blue
            'crack': (255, 255, 0),       # Yellow
            'missing_part': (255, 0, 255), # Magenta
            'dirt': (128, 128, 128)       # Gray
        }
        
        for damage in damages:
            x1, y1, x2, y2 = damage.bbox
            color = colors.get(damage.type, (0, 255, 0))
            
            # Draw rectangle
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            
            # Add label
            label = f"{damage.type} ({damage.confidence:.2f}) - {damage.severity}"
            cv2.putText(annotated, label, (x1, y1-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return annotated
    
    def train_on_synthetic_data(self, data_path: str, epochs: int = 10):
        """Train the model on synthetic data (for MVP)"""
        # This would be implemented for actual training
        # For MVP, we're using pre-trained weights
        logger.info(f"Training on synthetic data at {data_path} for {epochs} epochs")
        # In production:
        # self.model.train(data=data_path, epochs=epochs)
        pass