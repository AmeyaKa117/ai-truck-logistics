# models/comparison.py - Image Comparison Module

import numpy as np
import cv2
from typing import Dict, List, Tuple, Any
from skimage.metrics import structural_similarity as ssim
from scipy import ndimage
import logging

logger = logging.getLogger(__name__)

class ImageComparator:
    def __init__(self):
        """Initialize the image comparison module"""
        self.min_contour_area = 100  # Minimum area to consider as damage
        self.ssim_threshold = 0.95   # Threshold for structural similarity
        
    def compare(self, before: np.ndarray, after: np.ndarray) -> Dict[str, Any]:
        """Compare before and after images to find differences"""
        
        try:
            # Ensure images are same size
            before, after = self._align_images(before, after)
            
            # Convert to grayscale for comparison
            before_gray = cv2.cvtColor(before, cv2.COLOR_RGB2GRAY)
            after_gray = cv2.cvtColor(after, cv2.COLOR_RGB2GRAY)
            
            # Calculate SSIM
            similarity_score, diff_image = ssim(before_gray, after_gray, full=True)
            
            # Convert diff_image to uint8
            diff_image = (diff_image * 255).astype(np.uint8)
            
            # Threshold the difference image
            _, thresh = cv2.threshold(diff_image, 30, 255, cv2.THRESH_BINARY_INV)
            
            # Find contours of differences
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, 
                                          cv2.CHAIN_APPROX_SIMPLE)
            
            # Analyze differences
            differences = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > self.min_contour_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Extract ROI for both images
                    before_roi = before[y:y+h, x:x+w]
                    after_roi = after[y:y+h, x:x+w]
                    
                    # Analyze the difference
                    diff_type = self._classify_difference(before_roi, after_roi)
                    
                    differences.append({
                        'bbox': (x, y, x+w, y+h),
                        'area': area,
                        'type': diff_type,
                        'confidence': 1.0 - similarity_score
                    })
            
            # Create visualization
            visualization = self._create_diff_visualization(before, after, differences)
            
            return {
                'similarity_score': float(similarity_score),
                'differences_count': len(differences),
                'differences': differences,
                'has_new_damage': len(differences) > 0 and similarity_score < self.ssim_threshold,
                'visualization': visualization
            }
            
        except Exception as e:
            logger.error(f"Error in image comparison: {str(e)}")
            return {
                'similarity_score': 0.0,
                'differences_count': 0,
                'differences': [],
                'has_new_damage': False,
                'error': str(e)
            }
    
    def _align_images(self, img1: np.ndarray, img2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Align two images using feature matching"""
        
        # For MVP, just resize to same dimensions
        # In production, you'd use SIFT/ORB for proper alignment
        
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        
        if (h1, w1) != (h2, w2):
            # Resize second image to match first
            img2 = cv2.resize(img2, (w1, h1))
        
        # Advanced alignment (optional for MVP)
        try:
            # Convert to grayscale
            gray1 = cv2.cvtColor(img1, cv2.COLOR_RGB2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_RGB2GRAY)
            
            # Detect ORB features
            orb = cv2.ORB_create(500)
            kp1, des1 = orb.detectAndCompute(gray1, None)
            kp2, des2 = orb.detectAndCompute(gray2, None)
            
            if des1 is not None and des2 is not None and len(kp1) > 4 and len(kp2) > 4:
                # Match features
                matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                matches = matcher.match(des1, des2)
                matches = sorted(matches, key=lambda x: x.distance)
                
                if len(matches) > 4:
                    # Extract matched keypoints
                    src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                    dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                    
                    # Find homography
                    M, mask = cv2.findHomography(dst_pts, src_pts, cv2.RANSAC, 5.0)
                    
                    if M is not None:
                        # Warp second image to align with first
                        img2 = cv2.warpPerspective(img2, M, (w1, h1))
        except Exception as e:
            logger.warning(f"Could not perform advanced alignment: {str(e)}")
        
        return img1, img2
    
    def _classify_difference(self, before_roi: np.ndarray, 
                           after_roi: np.ndarray) -> str:
        """Classify the type of difference"""
        
        # Calculate color statistics
        before_mean = np.mean(before_roi)
        after_mean = np.mean(after_roi)
        
        # Brightness change
        brightness_change = after_mean - before_mean
        
        if brightness_change < -20:
            return 'new_damage'  # Darker area (shadow, dent)
        elif brightness_change > 20:
            return 'reflection'  # Brighter area (might be lighting)
        else:
            # Check for color changes
            if before_roi.shape[2] == 3:  # Color image
                before_std = np.std(before_roi, axis=(0, 1))
                after_std = np.std(after_roi, axis=(0, 1))
                std_change = np.mean(after_std - before_std)
                
                if std_change > 10:
                    return 'scratch'  # Increased variation
                else:
                    return 'surface_change'
            else:
                return 'unknown'
    
    def _create_diff_visualization(self, before: np.ndarray, 
                                  after: np.ndarray, 
                                  differences: List[Dict]) -> np.ndarray:
        """Create a visualization showing the differences"""
        
        # Create side-by-side comparison
        h, w = before.shape[:2]
        viz = np.zeros((h, w*2 + 10, 3), dtype=np.uint8)
        
        # Place images side by side
        viz[:, :w] = before
        viz[:, w+10:] = after
        
        # Add separator
        viz[:, w:w+10] = 255
        
        # Draw difference boxes on after image
        for diff in differences:
            x1, y1, x2, y2 = diff['bbox']
            
            # Color based on type
            colors = {
                'new_damage': (0, 0, 255),      # Red
                'scratch': (255, 0, 0),         # Blue
                'surface_change': (0, 255, 0),  # Green
                'reflection': (255, 255, 0),    # Yellow
                'unknown': (128, 128, 128)      # Gray
            }
            color = colors.get(diff['type'], (255, 255, 255))
            
            # Draw on after image (right side)
            cv2.rectangle(viz, (w+10+x1, y1), (w+10+x2, y2), color, 2)
            
            # Draw on before image too (for reference)
            cv2.rectangle(viz, (x1, y1), (x2, y2), color, 1)
            
            # Add label
            label = f"{diff['type']}"
            cv2.putText(viz, label, (w+10+x1, y1-5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Add text labels
        cv2.putText(viz, "BEFORE", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(viz, "AFTER", (w+20, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        return viz
    
    def calculate_change_mask(self, before: np.ndarray, 
                             after: np.ndarray) -> np.ndarray:
        """Calculate a binary mask of changes"""
        
        # Align images
        before, after = self._align_images(before, after)
        
        # Convert to grayscale
        before_gray = cv2.cvtColor(before, cv2.COLOR_RGB2GRAY)
        after_gray = cv2.cvtColor(after, cv2.COLOR_RGB2GRAY)
        
        # Calculate absolute difference
        diff = cv2.absdiff(before_gray, after_gray)
        
        # Threshold to create binary mask
        _, mask = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
        
        # Apply morphological operations to clean up
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        return mask