from typing import Optional

class OCRService:
    def extract_text(self, image_base64: Optional[str] = None) -> str:
        """
        Extracts text from a base64 encoded image.
        
        Args:
            image_base64: The base64 string of the image.
            
        Returns:
            Extracted text.
        """
        if not image_base64:
            return ""
        
        # Mock implementation for now
        # In a real system, this would call an OCR API (e.g., Tesseract, Google Cloud Vision)
        print("Mock OCR: Identifying text from image...")
        
        # Determine strictness/mock logic based on user input for testing? 
        # For now, return a dummy string if provided, or empty.
        
        return "water, sugar, high fructose corn syrup, salt, spinach, unknown_ingredient"
