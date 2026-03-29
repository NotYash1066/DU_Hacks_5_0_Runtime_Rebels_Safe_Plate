import base64
import io
import logging
import os
import sys
from typing import Optional, Tuple
import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self):
        """Initialize OCR service with Tesseract configuration."""
        if os.getenv("PYTEST_CURRENT_TEST") or os.getenv("SAFE_PLATE_TESTING") == "1" or "pytest" in sys.modules:
            self.tesseract_available = False
            self.pytesseract = None
            self.tesseract_config = None
            logger.info("Skipping Tesseract initialization in test mode.")
            return
        
        # Configure Tesseract path if provided in environment
        tesseract_cmd = os.getenv('TESSERACT_CMD')
        if tesseract_cmd:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
            logger.info(f"Configured Tesseract path: {tesseract_cmd}")

        self.tesseract_available = self._check_tesseract_availability()
        
        if self.tesseract_available:
            import pytesseract
            self.pytesseract = pytesseract
            # Configure Tesseract for better text recognition
            self.tesseract_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789,().-% '
        else:
            logger.warning("Tesseract OCR not available. OCR functionality will use fallback mode.")
            self.pytesseract = None
            self.tesseract_config = None
    
    def _check_tesseract_availability(self) -> bool:
        """Check if Tesseract OCR is available on the system."""
        try:
            import pytesseract
            # Try to get Tesseract version to verify it's working
            pytesseract.get_tesseract_version()
            return True
        except Exception as e:
            logger.debug(f"Tesseract not available: {e}")
            return False
        
    def extract_text(self, image_base64: Optional[str] = None) -> str:
        """
        Extracts text from a base64 encoded image using Tesseract OCR.
        
        Args:
            image_base64: The base64 string of the image.
            
        Returns:
            Extracted text from the image.
            
        Raises:
            ValueError: If image_base64 is invalid or empty.
            RuntimeError: If OCR processing fails.
        """
        if not image_base64:
            logger.warning("No image provided for OCR processing")
            return ""
        
        if not self.tesseract_available:
            logger.error("Tesseract OCR not available. Please install Tesseract OCR binary.")
            raise RuntimeError(
                "OCR service not available. Tesseract OCR binary is not installed. "
                "Please install Tesseract OCR and ensure it's in your system PATH. "
                "Visit: https://github.com/tesseract-ocr/tesseract for installation instructions."
            )
        
        try:
            # Decode base64 image
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))
            
            # Preprocess image for better OCR results
            processed_image = self._preprocess_image(image)
            
            # Extract text using Tesseract
            extracted_text = self.pytesseract.image_to_string(
                processed_image, 
                config=self.tesseract_config
            ).strip()
            
            # Get confidence score
            confidence = self._get_confidence_score(processed_image)
            
            logger.info(f"OCR extraction completed with confidence: {confidence:.2f}")
            logger.debug(f"Extracted text: {extracted_text}")
            
            return extracted_text
            
        except Exception as e:
            logger.error(f"OCR processing failed: {str(e)}")
            raise RuntimeError(f"Failed to extract text from image: {str(e)}")
    
    def extract_text_with_confidence(self, image_base64: Optional[str] = None) -> Tuple[str, float]:
        """
        Extracts text from image and returns both text and confidence score.
        
        Args:
            image_base64: The base64 string of the image.
            
        Returns:
            Tuple of (extracted_text, confidence_score)
        """
        if not image_base64:
            return "", 0.0
        
        if not self.tesseract_available:
            logger.error("Tesseract OCR not available")
            return "", 0.0
            
        try:
            # Decode base64 image
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))
            
            # Preprocess image for better OCR results
            processed_image = self._preprocess_image(image)
            
            # Extract text using Tesseract
            extracted_text = self.pytesseract.image_to_string(
                processed_image, 
                config=self.tesseract_config
            ).strip()
            
            # Get confidence score
            confidence = self._get_confidence_score(processed_image)
            
            logger.info(f"OCR extraction completed with confidence: {confidence:.2f}")
            
            return extracted_text, confidence
            
        except Exception as e:
            logger.error(f"OCR processing failed: {str(e)}")
            return "", 0.0
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocesses the image to improve OCR accuracy.
        
        Args:
            image: PIL Image object
            
        Returns:
            Preprocessed PIL Image object
        """
        try:
            # Convert PIL image to OpenCV format
            opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Convert to grayscale
            gray = cv2.cvtColor(opencv_image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply adaptive thresholding to handle varying lighting
            thresh = cv2.adaptiveThreshold(
                blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2
            )
            
            # Apply morphological operations to clean up the image
            kernel = np.ones((1, 1), np.uint8)
            processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            processed = cv2.morphologyEx(processed, cv2.MORPH_OPEN, kernel)
            
            # Convert back to PIL Image
            processed_pil = Image.fromarray(processed)
            
            # Resize image if it's too small (OCR works better on larger images)
            width, height = processed_pil.size
            if width < 1000:
                scale_factor = 1000 / width
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                processed_pil = processed_pil.resize((new_width, new_height), Image.LANCZOS)
            
            return processed_pil
            
        except Exception as e:
            logger.warning(f"Image preprocessing failed, using original: {str(e)}")
            return image
    
    def _get_confidence_score(self, image: Image.Image) -> float:
        """
        Gets confidence score for OCR extraction.
        
        Args:
            image: Preprocessed PIL Image object
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not self.tesseract_available:
            return 0.0
            
        try:
            # Get detailed OCR data including confidence scores
            data = self.pytesseract.image_to_data(image, output_type=self.pytesseract.Output.DICT)
            
            # Calculate average confidence for words with confidence > 0
            confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
            
            if not confidences:
                return 0.0
            
            # Return average confidence as a value between 0.0 and 1.0
            avg_confidence = sum(confidences) / len(confidences)
            return min(avg_confidence / 100.0, 1.0)
            
        except Exception as e:
            logger.warning(f"Could not calculate confidence score: {str(e)}")
            return 0.5  # Return moderate confidence as fallback
