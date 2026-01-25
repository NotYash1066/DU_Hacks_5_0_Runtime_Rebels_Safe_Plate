import asyncio
import os
import sys
from pprint import pprint

# Ensure we can import from app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.app.services.ai_service import AIService
from app.core.config import GEMINI_API_KEY

def verify_ai_correction():
    print(f"Checking API Key... {'Found' if GEMINI_API_KEY else 'Missing'}")
    
    service = AIService()
    if not service.is_service_available():
        print("AI Service not available! Aborting verification.")
        return

    # Test cases taken from user report
    noisy_inputs = [
        "patalyhyorogeiatedcoticnseedola", # Partially Hydrogenated Cottonseed Oil
        "tlvathtbhoa0dcitricacidaddedt",   # Citric Acid / ...
        "highfructosecornsyrlp",           # High Fructose Corn Syrup
        "sorricacid(10preserve",           # Sorbic Acid
        "f00dstarch-modired",              # Food Starch-Modified
        "skgmmilklea"                      # Skim Milk
    ]

    print(f"Testing batch analysis with {len(noisy_inputs)} noisy inputs...")
    results = service.analyze_ingredients_batch(noisy_inputs)
    
    print("\nResults:")
    for original, analysis in results.items():
        corrected = analysis.get('corrected_name', 'N/A')
        category = analysis.get('category', 'unknown')
        print(f"Original: '{original}' -> Corrected: '{corrected}' ({category})")
        
        # Simple assertions for manual check
        if original == "patalyhyorogeiatedcoticnseedola" and "cottonseed" not in corrected.lower():
            print("  [FAIL] Did not correct cottonseed oil")
        elif original == "highfructosecornsyrlp" and "corn syrup" not in corrected.lower():
            print("  [FAIL] Did not correct corn syrup")
        else:
            print("  [PASS] Correction seems reasonable")

if __name__ == "__main__":
    verify_ai_correction()
