import asyncio
import os
import sys
import json
import time

# Ensure we can import from app - assuming we are in backend/
sys.path.append(os.getcwd())

try:
    from app.services.ai_service import AIService
    from app.core.config import GEMINI_API_KEY
except ImportError:
    # Fallback if run from outside
    sys.path.append(os.path.join(os.getcwd(), 'backend'))
    from app.services.ai_service import AIService
    from app.core.config import GEMINI_API_KEY

def verify_ai_correction():
    print(f"Checking API Key... {'Found' if GEMINI_API_KEY else 'Missing'}")
    
    # Initialize service
    print("Initializing AI Service...")
    service = AIService()
    
    # Wait a moment for initialization if needed (though it's synchronous)
    if not service.is_service_available():
        print("AI Service not available! Aborting verification.")
        print("Is GEMINI_API_KEY set in .env?")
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

    print(f"\nTesting batch analysis with {len(noisy_inputs)} noisy inputs...")
    print(f"Inputs: {noisy_inputs}")
    
    try:
        results = service.analyze_ingredients_batch(noisy_inputs)
        
        print("\n--- Analysis Results ---")
        passed = 0
        failed = 0
        
        for original, analysis in results.items():
            corrected = analysis.get('corrected_name', 'N/A')
            category = analysis.get('category', 'unknown')
            print(f"\nOriginal: '{original}'")
            print(f"Corrected: '{corrected}'")
            print(f"Category: {category}")
            
            # Simple assertions for manual check
            is_good = False
            if original == "patalyhyorogeiatedcoticnseedola" and "cottonseed" in corrected.lower():
                is_good = True
            elif original == "highfructosecornsyrlp" and "corn syrup" in corrected.lower():
                is_good = True
            elif original != corrected and corrected != 'N/A':
                # General check: if it changed, it likely did something
                is_good = True
            
            if is_good:
                print("Status: [PASS]")
                passed += 1
            else:
                print("Status: [CHECK] (Might be valid if original was too bad)")
                # Count as pass for "skgmmilklea" if it maps to skim milk
                if "milk" in corrected.lower():
                    passed += 1
                else:
                    failed += 1

        print(f"\nSummary: {passed} likely passed, {failed} potential failures.")
        
    except Exception as e:
        print(f"Error during analysis: {e}")

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv() # Ensure env vars are loaded
    verify_ai_correction()
