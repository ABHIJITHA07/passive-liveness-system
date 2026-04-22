"""
Test script for PassiveLiveness API
Usage: python test_api.py
"""

import requests
import json
import time
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import io


class TestClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def health_check(self):
        """Test health endpoint"""
        print("\n" + "="*60)
        print("TEST: Health Check")
        print("="*60)
        try:
            response = self.session.get(f"{self.base_url}/health")
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            return response.status_code == 200
        except Exception as e:
            print(f"Error: {e}")
            return False
    
    def analyze_image(self, image_path: str):
        """Test image analysis endpoint"""
        print("\n" + "="*60)
        print(f"TEST: Analyze Image - {Path(image_path).name}")
        print("="*60)
        try:
            with open(image_path, 'rb') as f:
                files = {'file': f}
                start = time.time()
                response = self.session.post(
                    f"{self.base_url}/analyze",
                    files=files
                )
                elapsed = time.time() - start
            
            print(f"Status Code: {response.status_code}")
            print(f"Response Time: {elapsed:.2f}s")
            
            if response.status_code == 200:
                result = response.json()
                print(f"Prediction: {result['prediction']}")
                print(f"Spoof Score: {result['spoof_score']}")
                print(f"Confidence: {result['confidence']}%")
                print(f"Image Hash: {result['image_hash'][:16]}...")
                print(f"\nExplanations:")
                for i, exp in enumerate(result['explanations'], 1):
                    print(f"  {i}. {exp}")
                print(f"\nDetailed Scores:")
                scores = result['detailed_scores']
                for key, value in scores.items():
                    print(f"  {key}: {value}")
                return True
            else:
                print(f"Error: {response.text}")
                return False
        except Exception as e:
            print(f"Error: {e}")
            return False
    
    def generate_test_image_real(self) -> str:
        """Generate a synthetic realistic face image"""
        print("\n[Generating realistic test image...]")
        
        # Create image with skin tone base
        img = Image.new('RGB', (400, 500), color=(210, 170, 140))  # Skin tone
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # Draw face oval
        draw.ellipse([100, 80, 300, 350], fill=(215, 175, 145), outline=(190, 150, 120))
        
        # Draw eyes
        draw.ellipse([130, 150, 170, 190], fill=(255, 255, 255))  # White
        draw.ellipse([230, 150, 270, 190], fill=(255, 255, 255))
        draw.ellipse([145, 165, 160, 180], fill=(100, 60, 40))  # Pupil
        draw.ellipse([245, 165, 260, 180], fill=(100, 60, 40))
        draw.ellipse([150, 168, 156, 174], fill=(50, 30, 20))  # Iris
        draw.ellipse([250, 168, 256, 174], fill=(50, 30, 20))
        
        # Draw eyebrows
        draw.arc([120, 130, 180, 150], 0, 180, fill=(140, 100, 70), width=3)
        draw.arc([220, 130, 280, 150], 0, 180, fill=(140, 100, 70), width=3)
        
        # Draw nose
        draw.polygon([(200, 200), (185, 260), (215, 260)], fill=(205, 160, 130))
        
        # Draw mouth
        draw.arc([150, 280, 250, 340], 0, 180, fill=(180, 80, 60), width=4)
        draw.rectangle([150, 310, 250, 320], fill=(180, 80, 60))
        
        # Add slight texture noise for realism
        pixels = img.load()
        np.random.seed(42)
        for i in range(100, 300):
            for j in range(100, 400):
                r, g, b = pixels[i, j]
                noise = np.random.randint(-5, 5)
                pixels[i, j] = (
                    max(0, min(255, r + noise)),
                    max(0, min(255, g + noise)),
                    max(0, min(255, b + noise))
                )
        
        # Save
        path = "test_real_face.jpg"
        img.save(path, quality=95)
        print(f"  ✓ Created: {path}")
        return path
    
    def generate_test_image_spoof(self) -> str:
        """Generate a synthetic printed/replay image"""
        print("\n[Generating spoof test image...]")
        
        # Create smooth, printed appearance
        img = Image.new('RGB', (400, 500), color=(220, 180, 150))
        draw = ImageDraw.Draw(img)
        
        # Draw simple face with unnatural smoothness
        draw.ellipse([100, 80, 300, 350], fill=(220, 180, 150), outline=(100, 100, 100))
        
        # Draw eyes - flat, unnatural
        draw.ellipse([130, 150, 170, 190], fill=(200, 200, 200))
        draw.ellipse([230, 150, 270, 190], fill=(200, 200, 200))
        draw.ellipse([145, 165, 160, 180], fill=(50, 50, 50))
        draw.ellipse([245, 165, 260, 180], fill=(50, 50, 50))
        
        # Draw geometric shapes - unnatural appearance
        draw.rectangle([130, 200, 150, 220], fill=(100, 100, 100))
        draw.rectangle([250, 200, 270, 220], fill=(100, 100, 100))
        
        # Add bright spots (screen glare simulation)
        draw.rectangle([180, 120, 220, 160], fill=(255, 255, 255, 128))
        draw.ellipse([250, 80, 290, 120], fill=(255, 255, 200, 100))
        
        # Save
        path = "test_spoof_face.jpg"
        img.save(path, quality=95)
        print(f"  ✓ Created: {path}")
        return path
    
    def run_all_tests(self):
        """Run complete test suite"""
        print("\n" + "="*60)
        print("PASSIVE LIVENESS API - TEST SUITE")
        print("="*60)
        
        # Test health
        if not self.health_check():
            print("\n❌ Health check failed! Is the server running?")
            print("   Start the server with: python -m uvicorn main:app --reload")
            return
        
        print("\n✅ Health check passed!")
        
        # Generate test images
        real_image = self.generate_test_image_real()
        spoof_image = self.generate_test_image_spoof()
        
        # Test with real image
        print("\n" + "-"*60)
        print("TESTING WITH REALISTIC IMAGE (should be REAL)")
        print("-"*60)
        self.analyze_image(real_image)
        
        # Test with spoof image
        print("\n" + "-"*60)
        print("TESTING WITH SPOOFED IMAGE (should be SPOOF)")
        print("-"*60)
        self.analyze_image(spoof_image)
        
        # Summary
        print("\n" + "="*60)
        print("TEST SUITE COMPLETED")
        print("="*60)
        print("""
CURL EXAMPLES:

1. Health Check:
   curl -X GET "http://localhost:8000/health"

2. Analyze Image:
   curl -X POST "http://localhost:8000/analyze" \\
     -F "file=@test_real_face.jpg"

3. View API Docs:
   Open: http://localhost:8000/docs

NOTES:
- The system uses hybrid analysis combining Deep Learning + Classical Features
- Spoof Score combines: CNN (60%) + Texture (15%) + Blur (10%) + Reflection (10%) + Edges (5%)
- Inference time should be < 2 seconds on CPU
- Check detailed_scores in response for individual feature analysis
        """)


def main():
    client = TestClient()
    
    try:
        client.run_all_tests()
    except KeyboardInterrupt:
        print("\n\n❌ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")


if __name__ == "__main__":
    main()
