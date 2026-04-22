import torch
import torch.nn as nn
import torchvision.models as models
import numpy as np
from typing import Tuple, List, Dict
from image_processing import ImageProcessor
from feature_extractors import FeatureExtractor


class LivenessModel:
    """Deep learning model for spoof detection"""
    
    def __init__(self, device: str = 'cpu'):
        self.device = torch.device(device)
        self.model = self._load_model()
        self.model.eval()
    
    def _load_model(self) -> nn.Module:
        """Load pretrained ResNet18 for binary classification"""
        # Load pretrained ResNet18
        model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        
        # Modify final layer for binary classification (real vs spoof)
        num_ftrs = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Linear(num_ftrs, 512),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(512, 2)  # 2 classes: real and spoof
        )
        
        model = model.to(self.device)
        return model
    
    def predict(self, image_tensor: np.ndarray) -> Tuple[float, str]:
        """
        Predict liveness from preprocessed image
        Returns: (spoof_probability, prediction)
        """
        try:
            # Convert numpy array to torch tensor
            tensor = torch.from_numpy(image_tensor).unsqueeze(0).to(self.device)
            
            # Forward pass
            with torch.no_grad():
                outputs = self.model(tensor)
                probabilities = torch.softmax(outputs, dim=1)
            
            # Get spoof probability (class 1)
            spoof_prob = probabilities[0, 1].cpu().numpy()
            
            return float(spoof_prob), "CNN prediction successful"
        except Exception as e:
            print(f"Error in model prediction: {e}")
            return 0.5, f"Model inference failed: {str(e)}"


class LivenessAnalyzer:
    """Complete liveness detection pipeline"""
    
    def __init__(self):
        self.image_processor = ImageProcessor()
        self.feature_extractor = FeatureExtractor()
        self.model = LivenessModel(device='cpu')  # Use CPU for compatibility
    
    def analyze(self, image_bytes: bytes) -> Dict:
        """
        Complete analysis pipeline
        Returns: Dictionary with prediction, scores, and explanations
        """
        
        # 1. Validate image
        is_valid, validation_msg = self.image_processor.validate_image(image_bytes)
        if not is_valid:
            return {
                "prediction": "ERROR",
                "spoof_score": 0.0,
                "confidence": 0.0,
                "explanations": [validation_msg],
                "image_hash": self.image_processor.compute_image_hash(image_bytes),
                "error": validation_msg
            }
        
        # 2. Compute image hash
        image_hash = self.image_processor.compute_image_hash(image_bytes)
        
        # 3. Load image
        image = self.image_processor.load_image(image_bytes)
        if image is None:
            return {
                "prediction": "ERROR",
                "spoof_score": 0.0,
                "confidence": 0.0,
                "explanations": ["Failed to load image"],
                "image_hash": image_hash,
                "error": "Image loading failed"
            }
        
        # 4. Detect face
        face_roi = self.image_processor.detect_face(image)
        if face_roi is None:
            return {
                "prediction": "ERROR",
                "spoof_score": 0.0,
                "confidence": 0.0,
                "explanations": ["No face detected in image"],
                "image_hash": image_hash,
                "error": "No face detected"
            }
        
        # 5. Preprocess for model
        preprocessed = self.image_processor.preprocess_image(face_roi)
        if preprocessed is None:
            return {
                "prediction": "ERROR",
                "spoof_score": 0.0,
                "confidence": 0.0,
                "explanations": ["Image preprocessing failed"],
                "image_hash": image_hash,
                "error": "Preprocessing failed"
            }
        
        # 6. Prepare for torch
        torch_input = self.image_processor.preprocess_for_torch(preprocessed)
        if torch_input is None:
            return {
                "prediction": "ERROR",
                "spoof_score": 0.0,
                "confidence": 0.0,
                "explanations": ["Torch preprocessing failed"],
                "image_hash": image_hash,
                "error": "Torch preprocessing failed"
            }
        
        # 7. Extract classical features
        lbp_score, lbp_explain = self.feature_extractor.extract_lbp_features(preprocessed)
        blur_score, blur_explain = self.feature_extractor.extract_blur_features(preprocessed)
        reflection_score, reflection_explain = self.feature_extractor.extract_reflection_features(preprocessed)
        edge_score, edge_explain = self.feature_extractor.extract_edge_consistency(preprocessed)
        color_score, color_explain = self.feature_extractor.extract_color_distribution(preprocessed)
        
        # 8. Get deep learning prediction
        cnn_spoof_prob, cnn_msg = self.model.predict(torch_input)
        
        # 9. Combine scores using weighted fusion
        combined_spoof_score = (
            0.60 * cnn_spoof_prob +
            0.15 * lbp_score +
            0.10 * blur_score +
            0.10 * reflection_score +
            0.05 * edge_score
        )
        
        # 10. Determine prediction
        threshold = 0.5
        prediction = "SPOOF" if combined_spoof_score > threshold else "REAL"
        
        # 11. Build confidence score (inverse of spoof score)
        if prediction == "REAL":
            confidence = (1 - combined_spoof_score) * 100
        else:
            confidence = combined_spoof_score * 100
        
        # 12. Collect explanations
        explanations = []
        
        if lbp_score > 0.5:
            explanations.append(lbp_explain)
        if blur_score > 0.5:
            explanations.append(blur_explain)
        if reflection_score > 0.5:
            explanations.append(reflection_explain)
        if edge_score > 0.5:
            explanations.append(edge_explain)
        if color_score > 0.5:
            explanations.append(color_explain)
        
        # Add CNN confidence
        if cnn_spoof_prob > 0.7:
            explanations.append(f"Deep learning model indicates spoof characteristics (score: {cnn_spoof_prob:.2f})")
        elif cnn_spoof_prob < 0.3:
            explanations.append(f"Deep learning model indicates genuine characteristics (score: {cnn_spoof_prob:.2f})")
        
        # If no red flags found, add positive indicator
        if len(explanations) == 0:
            explanations.append("All liveness checks passed - appears to be genuine")
        
        # 13. Return results
        return {
            "prediction": prediction,
            "spoof_score": round(float(combined_spoof_score), 3),
            "confidence": round(float(confidence), 1),
            "explanations": explanations,
            "image_hash": image_hash,
            "detailed_scores": {
                "cnn_spoof_probability": round(float(cnn_spoof_prob), 3),
                "texture_analysis_score": round(float(lbp_score), 3),
                "blur_detection_score": round(float(blur_score), 3),
                "reflection_detection_score": round(float(reflection_score), 3),
                "edge_consistency_score": round(float(edge_score), 3),
                "color_distribution_score": round(float(color_score), 3)
            }
        }
