
import sys
import os
from dotenv import load_dotenv

# Add backend directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

load_dotenv()

from app.services.classifier import Classifier
from app.models.schemas import Category

def test_ai_fallback():
    print("Initializing Classifier...")
    # Initialize with default DB path (relative to where script is run, hopefully)
    # We might need to adjust path if run from backend/
    classifier = Classifier()
    
    # Test a known ingredient
    print("\nTesting known ingredient 'apple'...")
    apple = classifier.classify("apple")
    print(f"Result: {apple.name}, Category: {apple.category}, Confidence: {apple.confidence}")
    
    # Mock the AI service for testing without API Key
    from unittest.mock import MagicMock
    import app.services.ai_service
    
    # Mock the model
    mock_model = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '```json\n{"category": "green", "is_sugar": false, "sugar_severity": "none", "description": "A dragonfruit, also known as pitaya, rich in antioxidants."}\n```'
    mock_model.generate_content.return_value = mock_response
    
    # Inject mock
    ai_service_instance = app.services.ai_service.AIService()
    ai_service_instance.model = mock_model
    
    # Test an unknown ingredient
    unknown_item = "dragonfruit"
    print(f"\nTesting unknown ingredient '{unknown_item}' (with MOCK AI)...")
    result = classifier.classify(unknown_item)
    
    print("\nClassification Result:")
    print(f"Name: {result.name}")
    print(f"Confidence: {result.confidence}")
    print(f"Category: {result.category}")
    print(f"Description: {result.description}")
    
    if result.confidence > 0.0 and result.description != "Unknown ingredient - check manually.":
        print("\nSUCCESS: AI fallback triggered and returned results.")
    else:
        print("\nFAILURE: AI fallback did not trigger or returned empty.")

if __name__ == "__main__":
    test_ai_fallback()
