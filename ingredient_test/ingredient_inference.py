"""
Ingredient Inference Module

A PyTorch-based machine learning component that provides automated ingredient 
classification from food product images using a trained ResNet50 model.

This module is designed for deployment across multiple environments including 
Google Colab, local development, and production backends.

Dependencies:
- torch: PyTorch deep learning framework
- torchvision: Computer vision utilities and pretrained models
- pillow (PIL): Python Imaging Library for image processing
- numpy: Numerical computing library
- json: JSON parsing (built-in Python module)

Author: SafePlate Team
Version: 1.0.0
"""

import json
import os
from typing import Dict, List, Optional, Tuple, Union
import warnings

try:
    import torch
    import torch.nn as nn
    from torch import Tensor
    TORCH_AVAILABLE = True
except ImportError as e:
    TORCH_AVAILABLE = False
    TORCH_IMPORT_ERROR = str(e)

try:
    import torchvision.transforms as transforms
    from torchvision.models import resnet50, ResNet50_Weights
    TORCHVISION_AVAILABLE = True
except ImportError as e:
    TORCHVISION_AVAILABLE = False
    TORCHVISION_IMPORT_ERROR = str(e)

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError as e:
    PIL_AVAILABLE = False
    PIL_IMPORT_ERROR = str(e)

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError as e:
    NUMPY_AVAILABLE = False
    NUMPY_IMPORT_ERROR = str(e)


# Module Constants
MODULE_VERSION = "1.0.0"
MODULE_NAME = "ingredient_inference"

# Model Configuration Constants
DEFAULT_IMAGE_SIZE = 224
RESIZE_SIZE = 256
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# Default Model File Paths (at project root)
DEFAULT_MODEL_PATH = "./ingredient_model.pth"
DEFAULT_VOCAB_PATH = "./ingredient_vocab.json"

# Model Architecture Constants
EXPECTED_NUM_INGREDIENTS = 300  # Based on ingredient_vocab.json

# Inference Configuration Constants
DEFAULT_CONFIDENCE_THRESHOLD = 0.05
DEFAULT_TOP_K = 10
DEFAULT_BATCH_SIZE = 32

# Supported Image Formats
SUPPORTED_IMAGE_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}

# Error Messages
ERROR_MESSAGES = {
    'torch_missing': (
        "PyTorch is not installed. Please install it using:\n"
        "pip install torch torchvision\n"
        "For CUDA support, visit: https://pytorch.org/get-started/locally/"
    ),
    'torchvision_missing': (
        "Torchvision is not installed. Please install it using:\n"
        "pip install torchvision"
    ),
    'pil_missing': (
        "Pillow (PIL) is not installed. Please install it using:\n"
        "pip install Pillow"
    ),
    'numpy_missing': (
        "NumPy is not installed. Please install it using:\n"
        "pip install numpy"
    ),
    'model_file_not_found': (
        "Model file not found at specified path. Please ensure the .pth file exists."
    ),
    'vocab_file_not_found': (
        "Vocabulary file not found at specified path. Please ensure the .json file exists."
    ),
    'invalid_vocab_format': (
        "Vocabulary file format is invalid. Expected JSON format with ingredient names as keys "
        "and integer indices as values."
    ),
    'cuda_unavailable': (
        "CUDA requested but not available. Falling back to CPU."
    ),
    'unsupported_image_format': (
        f"Unsupported image format. Supported formats: {', '.join(SUPPORTED_IMAGE_FORMATS)}"
    ),
    'invalid_parameter_type': (
        "Invalid parameter type provided. Please check the parameter types and try again."
    ),
    'parameter_out_of_range': (
        "Parameter value is out of valid range. Please check the parameter constraints."
    ),
    'model_architecture_mismatch': (
        "Model architecture mismatch detected. The loaded model weights do not match the expected architecture."
    ),
    'insufficient_memory': (
        "Insufficient memory for the operation. Try reducing batch size or using CPU instead of CUDA."
    ),
    'image_processing_failed': (
        "Image processing failed. The image may be corrupted or in an unsupported format."
    ),
    'prediction_failed': (
        "Prediction generation failed. This may be due to model issues or invalid input data."
    ),
    'vocabulary_validation_failed': (
        "Vocabulary validation failed. The vocabulary structure is invalid or incomplete."
    ),
    'device_initialization_failed': (
        "Device initialization failed. Unable to configure the specified hardware device."
    ),
    'component_initialization_failed': (
        "Component initialization failed. One or more module components could not be initialized."
    ),
    'batch_processing_failed': (
        "Batch processing failed. Some images in the batch could not be processed."
    )
}


def check_dependencies():
    """
    Check if all required dependencies are available.
    
    Raises:
        ImportError: If any required dependency is missing with installation instructions.
    """
    missing_deps = []
    
    if not TORCH_AVAILABLE:
        missing_deps.append(('torch', ERROR_MESSAGES['torch_missing']))
    
    if not TORCHVISION_AVAILABLE:
        missing_deps.append(('torchvision', ERROR_MESSAGES['torchvision_missing']))
    
    if not PIL_AVAILABLE:
        missing_deps.append(('Pillow', ERROR_MESSAGES['pil_missing']))
    
    if not NUMPY_AVAILABLE:
        missing_deps.append(('numpy', ERROR_MESSAGES['numpy_missing']))
    
    if missing_deps:
        error_msg = "Missing required dependencies:\n\n"
        for dep_name, install_msg in missing_deps:
            error_msg += f"- {dep_name}: {install_msg}\n\n"
        raise ImportError(error_msg.strip())


def validate_parameter_type(param_value, param_name: str, expected_type, allow_none: bool = False):
    """
    Validate parameter type with descriptive error messages.
    
    Args:
        param_value: The parameter value to validate
        param_name (str): Name of the parameter for error messages
        expected_type: Expected type or tuple of types
        allow_none (bool): Whether None values are allowed
        
    Raises:
        TypeError: If parameter type is invalid
    """
    if allow_none and param_value is None:
        return
    
    if not isinstance(param_value, expected_type):
        if isinstance(expected_type, tuple):
            type_names = " or ".join(t.__name__ for t in expected_type)
        else:
            type_names = expected_type.__name__
        
        raise TypeError(
            f"Parameter '{param_name}' must be of type {type_names}, "
            f"got {type(param_value).__name__}: {repr(param_value)}\n"
            f"{ERROR_MESSAGES['invalid_parameter_type']}"
        )


def validate_parameter_range(param_value, param_name: str, min_val=None, max_val=None, 
                           inclusive_min: bool = True, inclusive_max: bool = True):
    """
    Validate parameter value is within specified range.
    
    Args:
        param_value: The parameter value to validate
        param_name (str): Name of the parameter for error messages
        min_val: Minimum allowed value (None for no minimum)
        max_val: Maximum allowed value (None for no maximum)
        inclusive_min (bool): Whether minimum is inclusive
        inclusive_max (bool): Whether maximum is inclusive
        
    Raises:
        ValueError: If parameter value is out of range
    """
    if min_val is not None:
        if inclusive_min and param_value < min_val:
            raise ValueError(
                f"Parameter '{param_name}' must be >= {min_val}, got {param_value}\n"
                f"{ERROR_MESSAGES['parameter_out_of_range']}"
            )
        elif not inclusive_min and param_value <= min_val:
            raise ValueError(
                f"Parameter '{param_name}' must be > {min_val}, got {param_value}\n"
                f"{ERROR_MESSAGES['parameter_out_of_range']}"
            )
    
    if max_val is not None:
        if inclusive_max and param_value > max_val:
            raise ValueError(
                f"Parameter '{param_name}' must be <= {max_val}, got {param_value}\n"
                f"{ERROR_MESSAGES['parameter_out_of_range']}"
            )
        elif not inclusive_max and param_value >= max_val:
            raise ValueError(
                f"Parameter '{param_name}' must be < {max_val}, got {param_value}\n"
                f"{ERROR_MESSAGES['parameter_out_of_range']}"
            )


def validate_string_parameter(param_value, param_name: str, allow_empty: bool = False):
    """
    Validate string parameter with comprehensive checks.
    
    Args:
        param_value: The parameter value to validate
        param_name (str): Name of the parameter for error messages
        allow_empty (bool): Whether empty strings are allowed
        
    Raises:
        TypeError: If parameter is not a string
        ValueError: If string is empty when not allowed
    """
    validate_parameter_type(param_value, param_name, str)
    
    if not allow_empty and not param_value.strip():
        raise ValueError(
            f"Parameter '{param_name}' cannot be empty or whitespace-only\n"
            f"Provided value: {repr(param_value)}"
        )


def handle_file_operation_error(operation: str, file_path: str, error: Exception) -> Exception:
    """
    Create descriptive error messages for file operation failures.
    
    Args:
        operation (str): Description of the file operation (e.g., "loading model")
        file_path (str): Path to the file that caused the error
        error (Exception): Original exception that occurred
        
    Returns:
        Exception: New exception with enhanced error message
    """
    error_type = type(error).__name__
    
    if isinstance(error, FileNotFoundError):
        enhanced_msg = (
            f"File not found during {operation}: {file_path}\n"
            f"Current working directory: {os.getcwd()}\n"
            f"Please verify the file path is correct and the file exists.\n"
            f"Original error: {str(error)}"
        )
        return FileNotFoundError(enhanced_msg)
    
    elif isinstance(error, PermissionError):
        enhanced_msg = (
            f"Permission denied during {operation}: {file_path}\n"
            f"Please check file permissions and ensure you have read access.\n"
            f"Original error: {str(error)}"
        )
        return PermissionError(enhanced_msg)
    
    elif isinstance(error, json.JSONDecodeError):
        enhanced_msg = (
            f"JSON parsing failed during {operation}: {file_path}\n"
            f"The file may be corrupted or contain invalid JSON format.\n"
            f"Error at line {error.lineno}, column {error.colno}: {error.msg}\n"
            f"Please verify the file contains valid JSON data."
        )
        return ValueError(enhanced_msg)
    
    else:
        enhanced_msg = (
            f"Unexpected error during {operation}: {file_path}\n"
            f"Error type: {error_type}\n"
            f"Error message: {str(error)}\n"
            f"Please verify the file is accessible and not corrupted."
        )
        return RuntimeError(enhanced_msg)


def handle_cuda_error(error: Exception, operation: str = "CUDA operation") -> Exception:
    """
    Handle CUDA-specific errors with helpful suggestions.
    
    Args:
        error (Exception): Original CUDA error
        operation (str): Description of the operation that failed
        
    Returns:
        Exception: Enhanced exception with CUDA-specific guidance
    """
    error_msg = str(error)
    
    if "out of memory" in error_msg.lower():
        enhanced_msg = (
            f"CUDA out of memory during {operation}.\n"
            f"Suggestions to resolve this issue:\n"
            f"1. Reduce batch size (try batch_size=1 for single images)\n"
            f"2. Use CPU device instead: device='cpu'\n"
            f"3. Clear CUDA cache: torch.cuda.empty_cache()\n"
            f"4. Close other GPU-intensive applications\n"
            f"5. Use a GPU with more memory\n"
            f"Original error: {error_msg}"
        )
        return RuntimeError(enhanced_msg)
    
    elif "device" in error_msg.lower():
        enhanced_msg = (
            f"CUDA device error during {operation}.\n"
            f"This may be due to:\n"
            f"1. CUDA driver issues\n"
            f"2. GPU hardware problems\n"
            f"3. Incompatible CUDA/PyTorch versions\n"
            f"Try using CPU device as fallback: device='cpu'\n"
            f"Original error: {error_msg}"
        )
        return RuntimeError(enhanced_msg)
    
    else:
        enhanced_msg = (
            f"CUDA error during {operation}.\n"
            f"Consider switching to CPU device for more stable operation.\n"
            f"Original error: {error_msg}"
        )
        return RuntimeError(enhanced_msg)


def create_initialization_error(component: str, error: Exception) -> RuntimeError:
    """
    Create descriptive initialization error messages.
    
    Args:
        component (str): Name of the component that failed to initialize
        error (Exception): Original error that occurred
        
    Returns:
        RuntimeError: Enhanced error with initialization context
    """
    error_type = type(error).__name__
    
    enhanced_msg = (
        f"Failed to initialize {component} component.\n"
        f"Error type: {error_type}\n"
        f"Error message: {str(error)}\n"
        f"{ERROR_MESSAGES['component_initialization_failed']}\n"
        f"Please check your configuration and try again."
    )
    
    return RuntimeError(enhanced_msg)


def validate_image_file(image_path: str) -> None:
    """
    Comprehensive validation of image file parameters and accessibility.
    
    Args:
        image_path (str): Path to the image file
        
    Raises:
        TypeError: If image_path is not a string
        ValueError: If image_path is empty or has unsupported format
        FileNotFoundError: If image file doesn't exist
    """
    # Validate parameter type
    validate_parameter_type(image_path, "image_path", str)
    
    # Validate parameter content
    validate_string_parameter(image_path, "image_path", allow_empty=False)
    
    # Check if file exists
    if not os.path.exists(image_path):
        raise FileNotFoundError(
            f"Image file not found: {image_path}\n"
            f"Current working directory: {os.getcwd()}\n"
            f"Please verify the image path is correct and the file exists."
        )
    
    # Validate file format
    _, ext = os.path.splitext(image_path.lower())
    if ext not in SUPPORTED_IMAGE_FORMATS:
        raise ValueError(
            f"Unsupported image format: {ext}\n"
            f"File: {image_path}\n"
            f"Supported formats: {', '.join(sorted(SUPPORTED_IMAGE_FORMATS))}\n"
            f"Please convert the image to a supported format."
        )
    
    # Check if file is readable
    try:
        with open(image_path, 'rb') as f:
            # Try to read first few bytes to verify file accessibility
            f.read(10)
    except PermissionError:
        raise PermissionError(
            f"Permission denied reading image file: {image_path}\n"
            f"Please check file permissions and ensure you have read access."
        )
    except Exception as e:
        raise IOError(
            f"Cannot access image file: {image_path}\n"
            f"Error: {str(e)}\n"
            f"The file may be corrupted or locked by another process."
        )


def validate_prediction_parameters(top_k: int, threshold: float, num_ingredients: int) -> None:
    """
    Validate prediction parameters with comprehensive checks.
    
    Args:
        top_k (int): Maximum number of predictions to return
        threshold (float): Minimum confidence threshold
        num_ingredients (int): Total number of ingredients in vocabulary
        
    Raises:
        TypeError: If parameters have incorrect types
        ValueError: If parameters are out of valid ranges
    """
    # Validate types
    validate_parameter_type(top_k, "top_k", int)
    validate_parameter_type(threshold, "threshold", (int, float))
    
    # Validate ranges
    validate_parameter_range(top_k, "top_k", min_val=1, max_val=num_ingredients)
    validate_parameter_range(threshold, "threshold", min_val=0.0, max_val=1.0)


def log_warning_with_context(message: str, context: dict = None) -> None:
    """
    Log warning messages with optional context information.
    
    Args:
        message (str): Warning message
        context (dict): Optional context information to include
    """
    warning_msg = f"Warning: {message}"
    
    if context:
        warning_msg += "\nContext:"
        for key, value in context.items():
            warning_msg += f"\n  {key}: {value}"
    
    warnings.warn(warning_msg, UserWarning, stacklevel=2)


def get_module_info() -> Dict[str, Union[str, bool]]:
    """
    Get information about the module and its dependencies.
    
    Returns:
        Dict containing module version and dependency availability status.
    """
    return {
        'module_name': MODULE_NAME,
        'version': MODULE_VERSION,
        'torch_available': TORCH_AVAILABLE,
        'torchvision_available': TORCHVISION_AVAILABLE,
        'pil_available': PIL_AVAILABLE,
        'numpy_available': NUMPY_AVAILABLE,
        'cuda_available': torch.cuda.is_available() if TORCH_AVAILABLE else False
    }


# Placeholder classes for future implementation
# These will be implemented in subsequent tasks

if TORCH_AVAILABLE:
    class IngredientPredictor(nn.Module):
        """
        PyTorch model class for ingredient prediction using ResNet50 backbone.
        
        This model matches the training architecture exactly:
        - ResNet50 backbone with ImageNet V2 pretrained weights
        - Custom classification head (2048 → num_ingredients)
        - Forward method returns raw logits (sigmoid applied during inference)
        
        Args:
            num_ingredients (int): Number of ingredient classes to predict
        """
        
        def __init__(self, num_ingredients: int):
            """
            Initialize IngredientPredictor with ResNet50 backbone.
            
            Args:
                num_ingredients (int): Number of ingredient classes in the vocabulary
                
            Raises:
                ValueError: If num_ingredients is not a positive integer
            """
            super(IngredientPredictor, self).__init__()
            
            # Validate input parameters
            if not isinstance(num_ingredients, int) or num_ingredients <= 0:
                raise ValueError(
                    f"num_ingredients must be a positive integer, got {num_ingredients}"
                )
            
            # Initialize ResNet50 with ImageNet V2 pretrained weights
            # This matches the training configuration exactly
            self.model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V2)
            
            # Replace the final fully connected layer with custom classification head
            # ResNet50 feature extractor outputs 2048 features
            # Map to num_ingredients classes for ingredient prediction
            self.model.fc = nn.Linear(2048, num_ingredients)
            
            # Store number of ingredients for reference
            self.num_ingredients = num_ingredients
        
        def forward(self, x: Tensor) -> Tensor:
            """
            Forward pass through the model.
            
            Args:
                x (Tensor): Input image tensor of shape (batch_size, 3, 224, 224)
                
            Returns:
                Tensor: Raw logits of shape (batch_size, num_ingredients)
                       Sigmoid activation is applied during inference, not here
            """
            # Forward pass through ResNet50 backbone and custom classification head
            # Returns raw logits - sigmoid activation applied during inference
            return self.model(x)
        
        def get_num_ingredients(self) -> int:
            """
            Get the number of ingredient classes this model predicts.
            
            Returns:
                int: Number of ingredient classes
            """
            return self.num_ingredients
        
        def get_model_info(self) -> Dict[str, Union[str, int]]:
            """
            Get information about the model architecture.
            
            Returns:
                Dict containing model architecture details
            """
            return {
                'backbone': 'ResNet50',
                'pretrained_weights': 'ImageNet V2',
                'num_ingredients': self.num_ingredients,
                'input_size': '224x224',
                'feature_dim': 2048,
                'output_activation': 'raw_logits'
            }
else:
    class IngredientPredictor:
        """
        PyTorch model class for ingredient prediction.
        Note: PyTorch not available - this is a placeholder.
        """
        
        def __init__(self, num_ingredients: int):
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        def forward(self, x):
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        def get_num_ingredients(self):
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        def get_model_info(self):
            raise ImportError(ERROR_MESSAGES['torch_missing'])


class ModelLoader:
    """
    Component responsible for loading PyTorch models and vocabulary files.
    
    This class provides static methods for:
    - Loading PyTorch model weights with error handling
    - Loading and validating vocabulary JSON files
    - Detecting optimal hardware device (CUDA/CPU)
    - Managing default file paths for model files
    """
    
    # Default file path constants for root-level model files
    DEFAULT_MODEL_PATH = DEFAULT_MODEL_PATH
    DEFAULT_VOCAB_PATH = DEFAULT_VOCAB_PATH
    
    @staticmethod
    def load_model(model_path: str, num_ingredients: int, device: torch.device) -> 'IngredientPredictor':
        """
        Load PyTorch model weights with comprehensive error handling.
        
        Args:
            model_path (str): Path to the .pth model file
            num_ingredients (int): Number of ingredient classes in vocabulary
            device (torch.device): Target device for model placement
            
        Returns:
            IngredientPredictor: Loaded model in evaluation mode
            
        Raises:
            FileNotFoundError: If model file doesn't exist at specified path
            RuntimeError: If model architecture mismatch during weight loading
            ValueError: If num_ingredients is invalid
            ImportError: If PyTorch dependencies are missing
            TypeError: If input parameters have incorrect types
        """
        # Check dependencies first
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        # Validate input parameters with enhanced error handling
        validate_parameter_type(model_path, "model_path", str)
        validate_string_parameter(model_path, "model_path", allow_empty=False)
        validate_parameter_type(num_ingredients, "num_ingredients", int)
        validate_parameter_range(num_ingredients, "num_ingredients", min_val=1)
        validate_parameter_type(device, "device", torch.device)
        
        # Check if model file exists with enhanced error message
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"{ERROR_MESSAGES['model_file_not_found']}\n"
                f"Specified path: {model_path}\n"
                f"Current working directory: {os.getcwd()}\n"
                f"Expected default path: {ModelLoader.DEFAULT_MODEL_PATH}\n"
                f"Please verify the model file exists and the path is correct."
            )
        
        # Check file accessibility
        try:
            with open(model_path, 'rb') as f:
                f.read(10)  # Try to read first few bytes
        except PermissionError as e:
            raise PermissionError(
                f"Permission denied accessing model file: {model_path}\n"
                f"Please check file permissions and ensure you have read access.\n"
                f"Original error: {str(e)}"
            )
        except Exception as e:
            raise IOError(
                f"Cannot access model file: {model_path}\n"
                f"The file may be corrupted or locked by another process.\n"
                f"Original error: {str(e)}"
            )
        
        try:
            # Create model instance with correct architecture
            model = IngredientPredictor(num_ingredients)
            
            # Load model weights with device mapping for compatibility
            # map_location ensures compatibility across different devices
            try:
                state_dict = torch.load(model_path, map_location=device)
            except Exception as e:
                if "CUDA" in str(e) or "cuda" in str(e):
                    raise handle_cuda_error(e, "model loading")
                else:
                    raise handle_file_operation_error("model loading", model_path, e)
            
            # Validate state dict structure
            if not isinstance(state_dict, dict):
                raise ValueError(
                    f"Invalid model file format: {model_path}\n"
                    f"Expected state dictionary, got {type(state_dict).__name__}\n"
                    f"The model file may be corrupted or saved incorrectly."
                )
            
            # Load state dict into model with enhanced error handling
            try:
                model.load_state_dict(state_dict)
            except RuntimeError as e:
                error_msg = str(e)
                if "size mismatch" in error_msg:
                    raise RuntimeError(
                        f"{ERROR_MESSAGES['model_architecture_mismatch']}\n"
                        f"Model file: {model_path}\n"
                        f"Expected ingredients: {num_ingredients}\n"
                        f"This usually indicates:\n"
                        f"1. Model was trained with different number of ingredients\n"
                        f"2. Vocabulary file doesn't match the model\n"
                        f"3. Model architecture has changed since training\n"
                        f"Original error: {error_msg}"
                    ) from e
                else:
                    raise RuntimeError(
                        f"Failed to load model weights from {model_path}\n"
                        f"This may be due to:\n"
                        f"1. Corrupted model file\n"
                        f"2. Incompatible PyTorch versions\n"
                        f"3. Model architecture mismatch\n"
                        f"Original error: {error_msg}"
                    ) from e
            
            # Move model to target device with error handling
            try:
                model = model.to(device)
            except Exception as e:
                if "CUDA" in str(e) or "cuda" in str(e):
                    raise handle_cuda_error(e, "moving model to device")
                else:
                    raise RuntimeError(
                        f"{ERROR_MESSAGES['device_initialization_failed']}\n"
                        f"Failed to move model to device: {device}\n"
                        f"Original error: {str(e)}"
                    ) from e
            
            # Set model to evaluation mode for inference
            model.eval()
            
            # Verify model is properly loaded
            try:
                # Test that model parameters are on correct device
                model_device = next(model.parameters()).device
                if model_device != device:
                    log_warning_with_context(
                        f"Model device mismatch detected",
                        {"expected_device": str(device), "actual_device": str(model_device)}
                    )
            except Exception as e:
                log_warning_with_context(
                    f"Could not verify model device placement: {str(e)}"
                )
            
            return model
            
        except (RuntimeError, ValueError, TypeError, ImportError) as e:
            # Re-raise our custom errors
            raise
        except Exception as e:
            # Handle any other unexpected errors
            raise create_initialization_error("model loading", e)
    
    @staticmethod
    def load_vocabulary(vocab_path: str) -> Tuple[Dict[str, int], Dict[int, str]]:
        """
        Load and validate vocabulary mappings from JSON file with comprehensive error handling.
        
        Args:
            vocab_path (str): Path to the vocabulary JSON file
            
        Returns:
            Tuple[Dict[str, int], Dict[int, str]]: Bidirectional mappings
                - ingredient_to_index: Maps ingredient names to indices
                - index_to_ingredient: Maps indices to ingredient names
                
        Raises:
            FileNotFoundError: If vocabulary file doesn't exist
            ValueError: If vocabulary format is invalid or malformed
            json.JSONDecodeError: If JSON parsing fails
            TypeError: If input parameters have incorrect types
        """
        # Validate input parameters with enhanced error handling
        validate_parameter_type(vocab_path, "vocab_path", str)
        validate_string_parameter(vocab_path, "vocab_path", allow_empty=False)
        
        # Check if vocabulary file exists
        if not os.path.exists(vocab_path):
            raise FileNotFoundError(
                f"{ERROR_MESSAGES['vocab_file_not_found']}\n"
                f"Specified path: {vocab_path}\n"
                f"Current working directory: {os.getcwd()}\n"
                f"Expected default path: {ModelLoader.DEFAULT_VOCAB_PATH}\n"
                f"Please verify the vocabulary file exists and the path is correct."
            )
        
        # Check file accessibility
        try:
            with open(vocab_path, 'r', encoding='utf-8') as f:
                f.read(10)  # Try to read first few characters
        except PermissionError as e:
            raise PermissionError(
                f"Permission denied accessing vocabulary file: {vocab_path}\n"
                f"Please check file permissions and ensure you have read access.\n"
                f"Original error: {str(e)}"
            )
        except UnicodeDecodeError as e:
            raise ValueError(
                f"Vocabulary file encoding error: {vocab_path}\n"
                f"Expected UTF-8 encoding. Please save the file with UTF-8 encoding.\n"
                f"Original error: {str(e)}"
            )
        except Exception as e:
            raise IOError(
                f"Cannot access vocabulary file: {vocab_path}\n"
                f"The file may be corrupted or locked by another process.\n"
                f"Original error: {str(e)}"
            )
        
        try:
            # Load JSON file with enhanced error handling
            with open(vocab_path, 'r', encoding='utf-8') as f:
                vocab_data = json.load(f)
            
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Failed to parse vocabulary JSON file: {vocab_path}\n"
                f"JSON parsing error at line {e.lineno}, column {e.colno}: {e.msg}\n"
                f"Please ensure the file contains valid JSON format.\n"
                f"Expected format: {{\"ingredient_name\": index, ...}}\n"
                f"Example: {{\"sugar\": 0, \"salt\": 1, \"flour\": 2}}"
            ) from e
        
        except Exception as e:
            raise handle_file_operation_error("vocabulary loading", vocab_path, e)
        
        # Validate vocabulary format with enhanced checks
        if not isinstance(vocab_data, dict):
            raise ValueError(
                f"{ERROR_MESSAGES['invalid_vocab_format']}\n"
                f"File: {vocab_path}\n"
                f"Expected dictionary/object, got {type(vocab_data).__name__}\n"
                f"Please ensure the JSON file contains a dictionary with ingredient mappings."
            )
        
        if not vocab_data:
            raise ValueError(
                f"Vocabulary file is empty: {vocab_path}\n"
                f"Expected ingredient name to index mappings.\n"
                f"Please ensure the file contains ingredient data."
            )
        
        # Validate vocabulary structure with detailed error reporting
        ingredient_to_index = {}
        indices_seen = set()
        validation_errors = []
        
        for ingredient_name, index in vocab_data.items():
            # Validate ingredient name
            if not isinstance(ingredient_name, str):
                validation_errors.append(
                    f"Invalid ingredient name type: {repr(ingredient_name)} "
                    f"(type: {type(ingredient_name).__name__}). Must be string."
                )
                continue
            
            if not ingredient_name.strip():
                validation_errors.append(
                    f"Empty ingredient name: {repr(ingredient_name)}. "
                    f"All ingredient names must be non-empty strings."
                )
                continue
            
            # Validate index
            if not isinstance(index, int):
                validation_errors.append(
                    f"Invalid index type for ingredient '{ingredient_name}': "
                    f"{repr(index)} (type: {type(index).__name__}). Must be integer."
                )
                continue
            
            if index < 0:
                validation_errors.append(
                    f"Invalid negative index for ingredient '{ingredient_name}': {index}. "
                    f"All indices must be non-negative."
                )
                continue
            
            # Check for duplicate indices
            if index in indices_seen:
                validation_errors.append(
                    f"Duplicate index {index} found for ingredient '{ingredient_name}'. "
                    f"All indices must be unique."
                )
                continue
            
            # Check for duplicate ingredient names (case-sensitive)
            if ingredient_name in ingredient_to_index:
                validation_errors.append(
                    f"Duplicate ingredient name: '{ingredient_name}'. "
                    f"All ingredient names must be unique."
                )
                continue
            
            ingredient_to_index[ingredient_name] = index
            indices_seen.add(index)
        
        # Report validation errors if any
        if validation_errors:
            error_msg = f"Vocabulary validation failed for file: {vocab_path}\n"
            error_msg += f"Found {len(validation_errors)} validation errors:\n"
            for i, error in enumerate(validation_errors[:10], 1):  # Show first 10 errors
                error_msg += f"  {i}. {error}\n"
            if len(validation_errors) > 10:
                error_msg += f"  ... and {len(validation_errors) - 10} more errors\n"
            error_msg += f"\nPlease fix these issues and try again."
            raise ValueError(error_msg)
        
        # Validate index continuity (should be 0, 1, 2, ..., n-1)
        expected_indices = set(range(len(ingredient_to_index)))
        if indices_seen != expected_indices:
            missing_indices = expected_indices - indices_seen
            extra_indices = indices_seen - expected_indices
            
            error_msg = (
                f"Vocabulary indices are not continuous from 0 to {len(ingredient_to_index)-1}.\n"
                f"File: {vocab_path}\n"
            )
            if missing_indices:
                error_msg += f"Missing indices: {sorted(list(missing_indices))}\n"
            if extra_indices:
                error_msg += f"Unexpected indices: {sorted(list(extra_indices))}\n"
            error_msg += (
                f"Please ensure indices form a continuous sequence starting from 0.\n"
                f"Expected: 0, 1, 2, ..., {len(ingredient_to_index)-1}"
            )
            raise ValueError(error_msg)
        
        # Validate expected vocabulary size
        if len(ingredient_to_index) != EXPECTED_NUM_INGREDIENTS:
            log_warning_with_context(
                f"Vocabulary size mismatch",
                {
                    "expected_ingredients": EXPECTED_NUM_INGREDIENTS,
                    "actual_ingredients": len(ingredient_to_index),
                    "vocab_file": vocab_path
                }
            )
        
        # Create bidirectional mappings
        index_to_ingredient = {index: ingredient for ingredient, index in ingredient_to_index.items()}
        
        # Final validation of bidirectional mapping consistency
        if len(index_to_ingredient) != len(ingredient_to_index):
            raise ValueError(
                f"Inconsistent mapping sizes after processing: {vocab_path}\n"
                f"ingredient_to_index: {len(ingredient_to_index)} entries\n"
                f"index_to_ingredient: {len(index_to_ingredient)} entries\n"
                f"This indicates a critical error in vocabulary processing."
            )
        
        return ingredient_to_index, index_to_ingredient
    
    @staticmethod
    def detect_device(device_preference: Optional[str] = None) -> torch.device:
        """
        Detect optimal hardware device with fallback logic and comprehensive error handling.
        
        Args:
            device_preference (Optional[str]): Preferred device ('cuda', 'cpu', or None for auto)
                                             If None, automatically selects best available device
                                             
        Returns:
            torch.device: Optimal device for model execution
            
        Raises:
            ImportError: If PyTorch is not available
            ValueError: If device_preference is invalid
            RuntimeError: If device initialization fails
        """
        # Check dependencies first
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        # Validate device preference with enhanced error handling
        valid_preferences = {'cuda', 'cpu', None}
        if device_preference not in valid_preferences:
            raise ValueError(
                f"Invalid device_preference: {repr(device_preference)}\n"
                f"Valid options: {[str(p) if p is not None else 'None' for p in valid_preferences]}\n"
                f"Use 'cuda' for GPU, 'cpu' for CPU, or None for automatic detection."
            )
        
        try:
            # Handle explicit device preference
            if device_preference == 'cpu':
                device = torch.device('cpu')
                return device
            
            elif device_preference == 'cuda':
                if not torch.cuda.is_available():
                    # CUDA requested but not available - provide detailed guidance
                    cuda_error_msg = (
                        f"{ERROR_MESSAGES['cuda_unavailable']}\n"
                        f"CUDA availability: {torch.cuda.is_available()}\n"
                        f"CUDA device count: {torch.cuda.device_count()}\n"
                    )
                    
                    # Add specific guidance based on system state
                    if torch.cuda.device_count() == 0:
                        cuda_error_msg += (
                            f"No CUDA devices detected. This may be due to:\n"
                            f"1. No NVIDIA GPU installed\n"
                            f"2. CUDA drivers not installed\n"
                            f"3. PyTorch installed without CUDA support\n"
                            f"Falling back to CPU device."
                        )
                    else:
                        cuda_error_msg += (
                            f"CUDA devices detected but not available. This may be due to:\n"
                            f"1. CUDA driver version mismatch\n"
                            f"2. GPU memory issues\n"
                            f"3. CUDA runtime problems\n"
                            f"Falling back to CPU device."
                        )
                    
                    log_warning_with_context(cuda_error_msg)
                    return torch.device('cpu')
                
                # CUDA is available - try to initialize
                try:
                    device = torch.device('cuda')
                    # Test CUDA device accessibility
                    torch.cuda.current_device()
                    return device
                except Exception as e:
                    error_msg = (
                        f"CUDA device initialization failed: {str(e)}\n"
                        f"Falling back to CPU device.\n"
                        f"This may be due to:\n"
                        f"1. GPU driver issues\n"
                        f"2. Insufficient GPU memory\n"
                        f"3. CUDA runtime problems"
                    )
                    log_warning_with_context(error_msg)
                    return torch.device('cpu')
            
            # Auto-detect optimal device (device_preference is None)
            else:
                if torch.cuda.is_available():
                    try:
                        # Test CUDA device accessibility
                        device = torch.device('cuda')
                        torch.cuda.current_device()
                        
                        # Get device information for logging
                        device_name = torch.cuda.get_device_name(0) if torch.cuda.device_count() > 0 else "Unknown"
                        memory_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3) if torch.cuda.device_count() > 0 else 0
                        
                        # Log successful CUDA detection
                        log_warning_with_context(
                            f"CUDA device detected and selected",
                            {
                                "device_name": device_name,
                                "memory_gb": f"{memory_gb:.1f}",
                                "device_count": torch.cuda.device_count()
                            }
                        )
                        
                        return device
                    except Exception as e:
                        # CUDA available but not accessible - fall back to CPU
                        error_msg = (
                            f"CUDA device available but not accessible: {str(e)}\n"
                            f"Falling back to CPU device for stable operation."
                        )
                        log_warning_with_context(error_msg)
                        return torch.device('cpu')
                else:
                    # No CUDA available - use CPU
                    return torch.device('cpu')
        
        except Exception as e:
            # Handle unexpected errors in device detection
            error_msg = (
                f"{ERROR_MESSAGES['device_initialization_failed']}\n"
                f"Unexpected error during device detection: {str(e)}\n"
                f"Falling back to CPU device."
            )
            log_warning_with_context(error_msg)
            
            # Always fall back to CPU as last resort
            try:
                return torch.device('cpu')
            except Exception as cpu_error:
                raise RuntimeError(
                    f"Critical error: Cannot initialize any device.\n"
                    f"CUDA error: {str(e)}\n"
                    f"CPU error: {str(cpu_error)}\n"
                    f"Please check your PyTorch installation."
                ) from cpu_error
    
    @staticmethod
    def get_device_info() -> Dict[str, Union[str, bool, int]]:
        """
        Get detailed information about available hardware devices.
        
        Returns:
            Dict containing device availability and specifications
            
        Raises:
            ImportError: If PyTorch is not available
        """
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        info = {
            'cuda_available': torch.cuda.is_available(),
            'cuda_device_count': torch.cuda.device_count() if torch.cuda.is_available() else 0,
            'current_device': str(torch.cuda.current_device()) if torch.cuda.is_available() else 'N/A',
        }
        
        # Add CUDA device names if available
        if torch.cuda.is_available():
            device_names = []
            for i in range(torch.cuda.device_count()):
                device_names.append(torch.cuda.get_device_name(i))
            info['cuda_device_names'] = device_names
        else:
            info['cuda_device_names'] = []
        
        return info


class ImagePreprocessor:
    """
    Component for image preprocessing and transformation.
    
    This class handles image preprocessing to match the exact training pipeline:
    - Resize to 256x256 pixels
    - Center crop to 224x224 pixels  
    - Convert to tensor with [0,1] normalization
    - Apply ImageNet normalization (mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    - Handle RGB conversion for incompatible formats
    
    The preprocessing pipeline must match training exactly for optimal inference performance.
    """
    
    def __init__(self):
        """
        Initialize preprocessing pipeline matching training transforms.
        
        Raises:
            ImportError: If required dependencies (torchvision, PIL) are not available
        """
        # Check dependencies
        if not TORCHVISION_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torchvision_missing'])
        
        if not PIL_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['pil_missing'])
        
        # Initialize preprocessing pipeline matching training configuration exactly
        # This pipeline must match the training preprocessing for optimal performance
        self.transform = transforms.Compose([
            # Resize to 256x256 using bilinear interpolation (default)
            transforms.Resize(RESIZE_SIZE),
            
            # Center crop to 224x224 (standard ResNet input size)
            transforms.CenterCrop(DEFAULT_IMAGE_SIZE),
            
            # Convert PIL Image to tensor with [0,1] normalization
            transforms.ToTensor(),
            
            # Apply ImageNet normalization (exact values from training)
            transforms.Normalize(
                mean=IMAGENET_MEAN,  # [0.485, 0.456, 0.406]
                std=IMAGENET_STD     # [0.229, 0.224, 0.225]
            )
        ])
    
    def preprocess_image(self, image_path: str) -> torch.Tensor:
        """
        Load and preprocess single image for inference with comprehensive error handling.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            torch.Tensor: Preprocessed image tensor of shape (1, 3, 224, 224)
                         Ready for model inference with batch dimension added
                         
        Raises:
            FileNotFoundError: If image file doesn't exist
            IOError: If image cannot be loaded or processed
            ValueError: If image_path is invalid or image format unsupported
            TypeError: If image_path has incorrect type
            ImportError: If required dependencies are missing
        """
        # Check dependencies
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        if not PIL_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['pil_missing'])
        
        # Validate input parameters with comprehensive checks
        validate_image_file(image_path)
        
        try:
            # Load image using PIL with enhanced error handling
            try:
                image = Image.open(image_path)
            except FileNotFoundError:
                # Re-raise with enhanced message (should not happen due to validation above)
                raise FileNotFoundError(
                    f"Image file not found: {image_path}\n"
                    f"The file may have been deleted after validation."
                )
            except PermissionError as e:
                raise PermissionError(
                    f"Permission denied reading image file: {image_path}\n"
                    f"Please check file permissions and ensure you have read access.\n"
                    f"Original error: {str(e)}"
                )
            except Exception as e:
                # Handle PIL-specific errors
                error_type = type(e).__name__
                if "cannot identify image file" in str(e).lower():
                    raise IOError(
                        f"{ERROR_MESSAGES['image_processing_failed']}\n"
                        f"File: {image_path}\n"
                        f"The file appears to be corrupted or not a valid image.\n"
                        f"Please verify the file is a valid image in a supported format.\n"
                        f"Supported formats: {', '.join(sorted(SUPPORTED_IMAGE_FORMATS))}"
                    ) from e
                elif "truncated" in str(e).lower():
                    raise IOError(
                        f"Image file is truncated or incomplete: {image_path}\n"
                        f"The file may be corrupted or partially downloaded.\n"
                        f"Please verify the file integrity and try again."
                    ) from e
                else:
                    raise IOError(
                        f"Failed to load image file: {image_path}\n"
                        f"Error type: {error_type}\n"
                        f"Error message: {str(e)}\n"
                        f"Please verify the file is a valid image."
                    ) from e
            
            # Validate image properties
            if image.size[0] == 0 or image.size[1] == 0:
                raise ValueError(
                    f"Invalid image dimensions: {image.size}\n"
                    f"File: {image_path}\n"
                    f"Image width and height must be greater than 0."
                )
            
            # Log image information for debugging
            original_mode = image.mode
            original_size = image.size
            
            # Convert to RGB format if necessary (handles RGBA, grayscale, etc.)
            # This ensures consistent 3-channel RGB format for all inputs
            if image.mode != 'RGB':
                try:
                    image = image.convert('RGB')
                except Exception as e:
                    raise IOError(
                        f"Failed to convert image to RGB format: {image_path}\n"
                        f"Original mode: {original_mode}\n"
                        f"Error: {str(e)}\n"
                        f"The image format may not be supported for conversion."
                    ) from e
            
            # Apply preprocessing transforms with error handling
            try:
                # This matches the training pipeline exactly
                preprocessed_tensor = self.transform(image)
            except Exception as e:
                error_type = type(e).__name__
                if "out of memory" in str(e).lower():
                    raise RuntimeError(
                        f"{ERROR_MESSAGES['insufficient_memory']}\n"
                        f"Image: {image_path}\n"
                        f"Original size: {original_size}\n"
                        f"Try using a smaller image or more memory."
                    ) from e
                else:
                    raise IOError(
                        f"Image preprocessing failed: {image_path}\n"
                        f"Original size: {original_size}\n"
                        f"Original mode: {original_mode}\n"
                        f"Error type: {error_type}\n"
                        f"Error: {str(e)}"
                    ) from e
            
            # Validate preprocessed tensor
            if preprocessed_tensor.dim() != 3:
                raise RuntimeError(
                    f"Preprocessing produced invalid tensor dimensions: {preprocessed_tensor.dim()}\n"
                    f"Expected 3 dimensions (C, H, W), got {preprocessed_tensor.shape}\n"
                    f"This indicates a critical error in the preprocessing pipeline."
                )
            
            if preprocessed_tensor.shape != (3, DEFAULT_IMAGE_SIZE, DEFAULT_IMAGE_SIZE):
                raise RuntimeError(
                    f"Preprocessing produced invalid tensor shape: {preprocessed_tensor.shape}\n"
                    f"Expected (3, {DEFAULT_IMAGE_SIZE}, {DEFAULT_IMAGE_SIZE})\n"
                    f"This indicates a critical error in the preprocessing pipeline."
                )
            
            # Add batch dimension for model inference (1, 3, 224, 224)
            # Model expects batch input even for single images
            preprocessed_tensor = preprocessed_tensor.unsqueeze(0)
            
            return preprocessed_tensor
            
        except (FileNotFoundError, PermissionError, IOError, ValueError, TypeError, ImportError, RuntimeError) as e:
            # Re-raise our custom errors
            raise
        except Exception as e:
            # Handle any other unexpected errors
            raise IOError(
                f"Unexpected error during image preprocessing: {image_path}\n"
                f"Error type: {type(e).__name__}\n"
                f"Error message: {str(e)}\n"
                f"Please verify the image file is valid and accessible."
            ) from e
    
    def preprocess_batch(self, image_paths: List[str]) -> torch.Tensor:
        """
        Batch preprocessing for multiple images with comprehensive error handling.
        
        Args:
            image_paths (List[str]): List of paths to image files
            
        Returns:
            torch.Tensor: Batch of preprocessed image tensors of shape (batch_size, 3, 224, 224)
                         Ready for batch model inference
                         
        Raises:
            ValueError: If image_paths is empty or contains invalid paths
            IOError: If any image cannot be loaded or processed
            TypeError: If input parameters have incorrect types
            ImportError: If required dependencies are missing
        """
        # Check dependencies
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        # Validate input parameters with enhanced error handling
        validate_parameter_type(image_paths, "image_paths", list)
        
        if not image_paths:
            raise ValueError(
                "image_paths cannot be empty\n"
                "Please provide at least one image path for batch processing."
            )
        
        # Validate all paths are strings and accessible
        validation_errors = []
        for i, path in enumerate(image_paths):
            try:
                validate_image_file(path)
            except (TypeError, ValueError, FileNotFoundError) as e:
                validation_errors.append(f"Index {i}: {str(e)}")
        
        # Report all validation errors at once
        if validation_errors:
            error_msg = f"Batch validation failed for {len(validation_errors)} out of {len(image_paths)} images:\n"
            for error in validation_errors[:5]:  # Show first 5 errors
                error_msg += f"  {error}\n"
            if len(validation_errors) > 5:
                error_msg += f"  ... and {len(validation_errors) - 5} more errors\n"
            error_msg += "Please fix these issues and try again."
            raise ValueError(error_msg)
        
        try:
            # Process each image and collect tensors
            processed_tensors = []
            failed_images = []
            processing_stats = {
                'total_images': len(image_paths),
                'processed_successfully': 0,
                'failed_processing': 0,
                'conversion_warnings': 0
            }
            
            for i, image_path in enumerate(image_paths):
                try:
                    # Preprocess single image (returns tensor with batch dim)
                    tensor = self.preprocess_image(image_path)
                    # Remove batch dimension for stacking (3, 224, 224)
                    tensor = tensor.squeeze(0)
                    processed_tensors.append(tensor)
                    processing_stats['processed_successfully'] += 1
                    
                except Exception as e:
                    failed_images.append((i, image_path, str(e)))
                    processing_stats['failed_processing'] += 1
            
            # Check if any images failed to process
            if failed_images:
                if len(failed_images) == len(image_paths):
                    # All images failed - this is a critical error
                    error_msg = f"All {len(image_paths)} images failed to process:\n"
                    for idx, path, error in failed_images[:3]:  # Show first 3 errors
                        error_msg += f"  [{idx}] {path}: {error}\n"
                    if len(failed_images) > 3:
                        error_msg += f"  ... and {len(failed_images) - 3} more errors\n"
                    error_msg += f"{ERROR_MESSAGES['batch_processing_failed']}"
                    raise IOError(error_msg)
                else:
                    # Some images failed - log warning but continue with successful ones
                    warning_msg = f"Failed to process {len(failed_images)} out of {len(image_paths)} images:\n"
                    for idx, path, error in failed_images[:3]:  # Show first 3 errors
                        warning_msg += f"  [{idx}] {path}: {error}\n"
                    if len(failed_images) > 3:
                        warning_msg += f"  ... and {len(failed_images) - 3} more errors\n"
                    warning_msg += "Continuing with successfully processed images only."
                    
                    log_warning_with_context(warning_msg, processing_stats)
            
            # Verify we have at least some processed images
            if not processed_tensors:
                raise IOError(
                    f"No images could be processed successfully from batch of {len(image_paths)} images.\n"
                    f"Please check that the image files are valid and accessible."
                )
            
            # Stack all tensors into batch (batch_size, 3, 224, 224)
            try:
                batch_tensor = torch.stack(processed_tensors, dim=0)
            except Exception as e:
                if "out of memory" in str(e).lower():
                    raise RuntimeError(
                        f"{ERROR_MESSAGES['insufficient_memory']}\n"
                        f"Batch size: {len(processed_tensors)} images\n"
                        f"Try reducing the batch size or using CPU instead of CUDA."
                    ) from e
                else:
                    raise RuntimeError(
                        f"Failed to create batch tensor from {len(processed_tensors)} processed images.\n"
                        f"Error: {str(e)}\n"
                        f"This may indicate inconsistent tensor shapes or memory issues."
                    ) from e
            
            # Validate final batch tensor
            expected_shape = (len(processed_tensors), 3, DEFAULT_IMAGE_SIZE, DEFAULT_IMAGE_SIZE)
            if batch_tensor.shape != expected_shape:
                raise RuntimeError(
                    f"Batch tensor has unexpected shape: {batch_tensor.shape}\n"
                    f"Expected: {expected_shape}\n"
                    f"This indicates a critical error in batch processing."
                )
            
            # Log successful batch processing
            if processing_stats['failed_processing'] == 0:
                log_warning_with_context(
                    f"Batch preprocessing completed successfully",
                    {
                        "total_images": processing_stats['total_images'],
                        "batch_shape": str(batch_tensor.shape)
                    }
                )
            
            return batch_tensor
            
        except (ValueError, TypeError, FileNotFoundError, IOError, RuntimeError, ImportError) as e:
            # Re-raise our custom errors
            raise
        except Exception as e:
            # Handle unexpected errors
            raise IOError(
                f"Unexpected error during batch preprocessing\n"
                f"Batch size: {len(image_paths)} images\n"
                f"Error type: {type(e).__name__}\n"
                f"Error message: {str(e)}"
            ) from e
    
    def get_transform_info(self) -> Dict[str, Union[str, int, List[float]]]:
        """
        Get information about the preprocessing transform pipeline.
        
        Returns:
            Dict containing transform configuration details
        """
        return {
            'resize_size': RESIZE_SIZE,
            'crop_size': DEFAULT_IMAGE_SIZE,
            'normalization_mean': IMAGENET_MEAN,
            'normalization_std': IMAGENET_STD,
            'output_shape': f"(batch_size, 3, {DEFAULT_IMAGE_SIZE}, {DEFAULT_IMAGE_SIZE})",
            'supported_formats': list(SUPPORTED_IMAGE_FORMATS),
            'rgb_conversion': True
        }
    
    def validate_image_format(self, image_path: str) -> bool:
        """
        Validate if image format is supported.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            bool: True if format is supported, False otherwise
        """
        if not isinstance(image_path, str):
            return False
        
        # Extract file extension
        _, ext = os.path.splitext(image_path.lower())
        return ext in SUPPORTED_IMAGE_FORMATS


class VocabularyManager:
    """
    Component for managing ingredient name mappings and validation.
    
    This class handles bidirectional ingredient ↔ index mappings for the 300 ingredients
    in the vocabulary file. It supports multilingual ingredient names (French, English, 
    Spanish, German) and provides validation methods to ensure vocabulary integrity.
    
    The vocabulary manager ensures:
    - Bidirectional mappings between ingredient names and indices
    - Vocabulary validation (continuous indices 0-299)
    - Multilingual ingredient name support
    - Efficient lookup operations for both directions
    """
    
    def __init__(self, ingredient_to_index: Dict[str, int]):
        """
        Initialize VocabularyManager with ingredient-to-index mappings.
        
        Args:
            ingredient_to_index (Dict[str, int]): Dictionary mapping ingredient names to indices
                                                 Expected to contain 300 ingredients with indices 0-299
                                                 
        Raises:
            ValueError: If vocabulary structure is invalid or incomplete
            TypeError: If input parameters have incorrect types
        """
        # Validate input parameters
        if not isinstance(ingredient_to_index, dict):
            raise TypeError(
                f"ingredient_to_index must be a dictionary, got {type(ingredient_to_index).__name__}"
            )
        
        if not ingredient_to_index:
            raise ValueError("ingredient_to_index cannot be empty")
        
        # Store the original mapping
        self.ingredient_to_index = ingredient_to_index.copy()
        
        # Create reverse mapping (index to ingredient)
        self.index_to_ingredient = {int(index): name for name, index in ingredient_to_index.items()}
        
        # Store vocabulary metadata
        self.num_ingredients = len(ingredient_to_index)
        self.max_index = max(ingredient_to_index.values()) if ingredient_to_index else -1
        self.min_index = min(ingredient_to_index.values()) if ingredient_to_index else -1
        
        # Validate vocabulary structure during initialization
        self.validate_vocabulary()
        
        # Create normalized name lookup for case-insensitive searches (optional enhancement)
        self._normalized_lookup = {name.lower().strip(): name for name in ingredient_to_index.keys()}
    
    def get_ingredient_name(self, index: int) -> str:
        """
        Get ingredient name from model output index.
        
        Args:
            index (int): Model output index (should be 0-299 for valid ingredients)
            
        Returns:
            str: Ingredient name corresponding to the index
            
        Raises:
            TypeError: If index is not an integer
            KeyError: If index is not found in vocabulary
            ValueError: If index is out of valid range
        """
        # Validate input type
        if not isinstance(index, int):
            raise TypeError(f"index must be an integer, got {type(index).__name__}")
        
        # Check if index is in valid range
        if index < 0:
            raise ValueError(f"index must be non-negative, got {index}")
        
        if index > self.max_index:
            raise ValueError(
                f"index {index} is out of range. Valid range: 0-{self.max_index}"
            )
        
        # Look up ingredient name
        if index not in self.index_to_ingredient:
            raise KeyError(
                f"index {index} not found in vocabulary. "
                f"Available indices: 0-{self.max_index}"
            )
        
        return self.index_to_ingredient[index]
    
    def get_ingredient_index(self, name: str) -> int:
        """
        Get index for ingredient name.
        
        Args:
            name (str): Ingredient name (case-sensitive by default)
            
        Returns:
            int: Index corresponding to the ingredient name
            
        Raises:
            TypeError: If name is not a string
            KeyError: If ingredient name is not found in vocabulary
            ValueError: If name is empty or invalid
        """
        # Validate input type
        if not isinstance(name, str):
            raise TypeError(f"name must be a string, got {type(name).__name__}")
        
        # Validate name is not empty
        if not name.strip():
            raise ValueError("ingredient name cannot be empty or whitespace-only")
        
        # Look up ingredient index (exact match first)
        if name in self.ingredient_to_index:
            return self.ingredient_to_index[name]
        
        # Try case-insensitive lookup as fallback
        normalized_name = name.lower().strip()
        if normalized_name in self._normalized_lookup:
            original_name = self._normalized_lookup[normalized_name]
            return self.ingredient_to_index[original_name]
        
        # If not found, raise descriptive error
        raise KeyError(
            f"ingredient name '{name}' not found in vocabulary. "
            f"Total ingredients: {self.num_ingredients}. "
            f"Use get_all_ingredient_names() to see available ingredients."
        )
    
    def validate_vocabulary(self) -> bool:
        """
        Validate vocabulary structure and completeness.
        
        Performs comprehensive validation including:
        - Continuous indices from 0 to n-1
        - No duplicate ingredient names or indices
        - Non-empty ingredient names
        - Expected vocabulary size (300 ingredients)
        
        Returns:
            bool: True if vocabulary is valid
            
        Raises:
            ValueError: If vocabulary structure is invalid with detailed error message
        """
        # Check for empty vocabulary
        if not self.ingredient_to_index:
            raise ValueError("Vocabulary is empty")
        
        # Validate expected vocabulary size (300 ingredients)
        if self.num_ingredients != EXPECTED_NUM_INGREDIENTS:
            raise ValueError(
                f"Expected {EXPECTED_NUM_INGREDIENTS} ingredients, got {self.num_ingredients}. "
                f"Please ensure the vocabulary file contains all required ingredients."
            )
        
        # Collect all indices and validate structure
        indices_seen = set()
        ingredient_names_seen = set()
        
        for ingredient_name, index in self.ingredient_to_index.items():
            # Validate ingredient name
            if not isinstance(ingredient_name, str):
                raise ValueError(
                    f"Invalid ingredient name type: {type(ingredient_name).__name__}. "
                    f"All ingredient names must be strings."
                )
            
            if not ingredient_name.strip():
                raise ValueError(
                    f"Invalid ingredient name: {repr(ingredient_name)}. "
                    f"All ingredient names must be non-empty strings."
                )
            
            # Check for duplicate ingredient names
            if ingredient_name in ingredient_names_seen:
                raise ValueError(
                    f"Duplicate ingredient name found: '{ingredient_name}'. "
                    f"All ingredient names must be unique."
                )
            ingredient_names_seen.add(ingredient_name)
            
            # Validate index
            if not isinstance(index, int):
                raise ValueError(
                    f"Invalid index type for ingredient '{ingredient_name}': {type(index).__name__}. "
                    f"All indices must be integers."
                )
            
            if index < 0:
                raise ValueError(
                    f"Invalid index for ingredient '{ingredient_name}': {index}. "
                    f"All indices must be non-negative."
                )
            
            # Check for duplicate indices
            if index in indices_seen:
                raise ValueError(
                    f"Duplicate index {index} found for ingredient '{ingredient_name}'. "
                    f"All indices must be unique."
                )
            indices_seen.add(index)
        
        # Validate index continuity (should be 0, 1, 2, ..., n-1)
        expected_indices = set(range(self.num_ingredients))
        if indices_seen != expected_indices:
            missing_indices = expected_indices - indices_seen
            extra_indices = indices_seen - expected_indices
            
            error_msg = f"Vocabulary indices are not continuous from 0 to {self.num_ingredients-1}."
            if missing_indices:
                error_msg += f"\nMissing indices: {sorted(list(missing_indices))}"
            if extra_indices:
                error_msg += f"\nUnexpected indices: {sorted(list(extra_indices))}"
            
            raise ValueError(error_msg)
        
        # Validate reverse mapping consistency
        if len(self.index_to_ingredient) != len(self.ingredient_to_index):
            raise ValueError(
                f"Inconsistent mapping sizes: "
                f"ingredient_to_index has {len(self.ingredient_to_index)} entries, "
                f"index_to_ingredient has {len(self.index_to_ingredient)} entries"
            )
        
        return True
    
    def get_all_ingredient_names(self) -> List[str]:
        """
        Get list of all ingredient names in the vocabulary.
        
        Returns:
            List[str]: Sorted list of all ingredient names
        """
        return sorted(self.ingredient_to_index.keys())
    
    def get_all_indices(self) -> List[int]:
        """
        Get list of all valid indices in the vocabulary.
        
        Returns:
            List[int]: Sorted list of all valid indices (0 to n-1)
        """
        return sorted(self.index_to_ingredient.keys())
    
    def contains_ingredient(self, name: str) -> bool:
        """
        Check if ingredient name exists in vocabulary.
        
        Args:
            name (str): Ingredient name to check
            
        Returns:
            bool: True if ingredient exists, False otherwise
        """
        if not isinstance(name, str):
            return False
        
        # Check exact match first
        if name in self.ingredient_to_index:
            return True
        
        # Check case-insensitive match
        normalized_name = name.lower().strip()
        return normalized_name in self._normalized_lookup
    
    def contains_index(self, index: int) -> bool:
        """
        Check if index exists in vocabulary.
        
        Args:
            index (int): Index to check
            
        Returns:
            bool: True if index exists, False otherwise
        """
        if not isinstance(index, int):
            return False
        
        return index in self.index_to_ingredient
    
    def get_vocabulary_stats(self) -> Dict[str, Union[int, str, List[str]]]:
        """
        Get comprehensive statistics about the vocabulary.
        
        Returns:
            Dict containing vocabulary statistics and metadata
        """
        # Analyze multilingual content
        language_patterns = {
            'french': ['é', 'è', 'à', 'ç', 'ô', 'û', 'ê', 'ï'],
            'spanish': ['ñ', 'ú', 'í', 'ó', 'á'],
            'german': ['ü', 'ö', 'ä', 'ß']
        }
        
        language_counts = {lang: 0 for lang in language_patterns.keys()}
        language_counts['english'] = 0
        
        for ingredient_name in self.ingredient_to_index.keys():
            name_lower = ingredient_name.lower()
            
            # Check for language-specific characters
            found_language = False
            for lang, patterns in language_patterns.items():
                if any(char in name_lower for char in patterns):
                    language_counts[lang] += 1
                    found_language = True
                    break
            
            # If no special characters found, assume English
            if not found_language:
                language_counts['english'] += 1
        
        # Find longest and shortest ingredient names
        names = list(self.ingredient_to_index.keys())
        longest_name = max(names, key=len) if names else ""
        shortest_name = min(names, key=len) if names else ""
        
        return {
            'total_ingredients': self.num_ingredients,
            'index_range': f"0-{self.max_index}",
            'longest_ingredient_name': longest_name,
            'shortest_ingredient_name': shortest_name,
            'average_name_length': sum(len(name) for name in names) / len(names) if names else 0,
            'language_distribution': language_counts,
            'multilingual_support': sum(language_counts.values()) > language_counts['english'],
            'vocabulary_valid': True  # If we reach here, validation passed
        }
    
    def search_ingredients(self, query: str, limit: int = 10) -> List[Tuple[str, int]]:
        """
        Search for ingredients containing the query string.
        
        Args:
            query (str): Search query (case-insensitive)
            limit (int): Maximum number of results to return
            
        Returns:
            List[Tuple[str, int]]: List of (ingredient_name, index) tuples matching the query
            
        Raises:
            TypeError: If query is not a string or limit is not an integer
            ValueError: If query is empty or limit is invalid
        """
        # Validate input parameters
        if not isinstance(query, str):
            raise TypeError(f"query must be a string, got {type(query).__name__}")
        
        if not isinstance(limit, int):
            raise TypeError(f"limit must be an integer, got {type(limit).__name__}")
        
        if not query.strip():
            raise ValueError("query cannot be empty or whitespace-only")
        
        if limit <= 0:
            raise ValueError(f"limit must be positive, got {limit}")
        
        # Perform case-insensitive search
        query_lower = query.lower().strip()
        matches = []
        
        for ingredient_name, index in self.ingredient_to_index.items():
            if query_lower in ingredient_name.lower():
                matches.append((ingredient_name, index))
        
        # Sort by ingredient name and limit results
        matches.sort(key=lambda x: x[0])
        return matches[:limit]
    
    def __len__(self) -> int:
        """Return the number of ingredients in the vocabulary."""
        return self.num_ingredients
    
    def __contains__(self, item: Union[str, int]) -> bool:
        """
        Check if ingredient name or index exists in vocabulary.
        
        Args:
            item: Ingredient name (str) or index (int) to check
            
        Returns:
            bool: True if item exists in vocabulary
        """
        if isinstance(item, str):
            return self.contains_ingredient(item)
        elif isinstance(item, int):
            return self.contains_index(item)
        else:
            return False
    
    def __repr__(self) -> str:
        """Return string representation of VocabularyManager."""
        return (
            f"VocabularyManager(ingredients={self.num_ingredients}, "
            f"indices=0-{self.max_index})"
        )
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        stats = self.get_vocabulary_stats()
        return (
            f"VocabularyManager: {stats['total_ingredients']} ingredients "
            f"(indices {stats['index_range']}, multilingual: {stats['multilingual_support']})"
        )


class PredictionEngine:
    """
    Core component for generating ingredient predictions with confidence scoring.
    
    This class handles the core inference logic including:
    - Model forward pass with torch.no_grad() context for performance
    - Sigmoid activation to convert logits to probabilities
    - Confidence filtering using configurable thresholds
    - Top-k selection sorted by confidence scores
    - Proper device placement for tensors (CPU/CUDA)
    - Integration with vocabulary manager for name mapping
    
    The prediction engine is designed for production use with optimized
    memory management and efficient batch processing capabilities.
    """
    
    def __init__(self, model: 'IngredientPredictor', vocab_manager: VocabularyManager, device: torch.device):
        """
        Initialize prediction engine with loaded model and vocabulary.
        
        Args:
            model (IngredientPredictor): Loaded PyTorch model in evaluation mode
            vocab_manager (VocabularyManager): Vocabulary manager for index-to-name mapping
            device (torch.device): Device for tensor operations (CPU/CUDA)
            
        Raises:
            TypeError: If input parameters have incorrect types
            ValueError: If model is not in evaluation mode
            ImportError: If PyTorch dependencies are missing
        """
        # Check dependencies
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        # Validate input parameters
        if not isinstance(model, IngredientPredictor):
            raise TypeError(
                f"model must be an IngredientPredictor instance, got {type(model).__name__}"
            )
        
        if not isinstance(vocab_manager, VocabularyManager):
            raise TypeError(
                f"vocab_manager must be a VocabularyManager instance, got {type(vocab_manager).__name__}"
            )
        
        if not isinstance(device, torch.device):
            raise TypeError(
                f"device must be a torch.device instance, got {type(device).__name__}"
            )
        
        # Verify model is in evaluation mode
        if model.training:
            raise ValueError(
                "Model must be in evaluation mode for inference. "
                "Call model.eval() before passing to PredictionEngine."
            )
        
        # Store components
        self.model = model
        self.vocab_manager = vocab_manager
        self.device = device
        
        # Verify model and vocabulary compatibility
        model_num_ingredients = model.get_num_ingredients()
        vocab_num_ingredients = len(vocab_manager)
        
        if model_num_ingredients != vocab_num_ingredients:
            raise ValueError(
                f"Model and vocabulary size mismatch: "
                f"model expects {model_num_ingredients} ingredients, "
                f"vocabulary has {vocab_num_ingredients} ingredients"
            )
        
        # Store metadata for reference
        self.num_ingredients = model_num_ingredients
        
        # Initialize sigmoid activation for probability conversion
        self.sigmoid = torch.nn.Sigmoid()
    
    def predict(self, image_tensor: torch.Tensor, top_k: int = DEFAULT_TOP_K, 
                threshold: float = DEFAULT_CONFIDENCE_THRESHOLD) -> List[Tuple[str, float]]:
        """
        Generate predictions with confidence filtering and top-k selection with comprehensive error handling.
        
        Args:
            image_tensor (torch.Tensor): Preprocessed image tensor of shape (batch_size, 3, 224, 224)
            top_k (int): Maximum number of predictions to return (default: 10)
            threshold (float): Minimum confidence threshold for predictions (default: 0.05)
            
        Returns:
            List[Tuple[str, float]]: List of (ingredient_name, confidence_score) tuples
                                   Sorted by confidence score in descending order
                                   Limited to top_k results above threshold
                                   
        Raises:
            TypeError: If input parameters have incorrect types
            ValueError: If parameters are out of valid ranges
            RuntimeError: If prediction fails due to model or device issues
            ImportError: If PyTorch dependencies are missing
        """
        # Check dependencies
        if not TORCH_AVAILABLE:
            raise ImportError(ERROR_MESSAGES['torch_missing'])
        
        # Validate input parameters with comprehensive error handling
        validate_parameter_type(image_tensor, "image_tensor", torch.Tensor)
        validate_prediction_parameters(top_k, threshold, self.num_ingredients)
        
        # Validate tensor shape with detailed error messages
        if image_tensor.dim() != 4:
            raise ValueError(
                f"image_tensor must be 4-dimensional (batch_size, channels, height, width)\n"
                f"Got {image_tensor.dim()} dimensions with shape {image_tensor.shape}\n"
                f"Expected shape: (batch_size, 3, {DEFAULT_IMAGE_SIZE}, {DEFAULT_IMAGE_SIZE})"
            )
        
        batch_size, channels, height, width = image_tensor.shape
        if channels != 3 or height != DEFAULT_IMAGE_SIZE or width != DEFAULT_IMAGE_SIZE:
            raise ValueError(
                f"image_tensor must have shape (batch_size, 3, {DEFAULT_IMAGE_SIZE}, {DEFAULT_IMAGE_SIZE})\n"
                f"Got shape: {image_tensor.shape}\n"
                f"Please ensure images are properly preprocessed using ImagePreprocessor."
            )
        
        if batch_size == 0:
            raise ValueError(
                "image_tensor cannot have batch_size = 0\n"
                "Please provide at least one image for prediction."
            )
        
        try:
            # Move tensor to correct device for model inference with error handling
            try:
                original_device = image_tensor.device
                image_tensor = image_tensor.to(self.device)
            except Exception as e:
                if "CUDA" in str(e) or "cuda" in str(e):
                    raise handle_cuda_error(e, "moving input tensor to device")
                else:
                    raise RuntimeError(
                        f"Failed to move input tensor to device {self.device}\n"
                        f"Original tensor device: {original_device}\n"
                        f"Target device: {self.device}\n"
                        f"Error: {str(e)}"
                    ) from e
            
            # Perform inference with gradient computation disabled for performance
            # torch.no_grad() prevents gradient computation, reducing memory usage
            # and improving inference speed
            try:
                with torch.no_grad():
                    # Forward pass through model to get raw logits
                    logits = self.model(image_tensor)
                    
                    # Validate model output
                    if not isinstance(logits, torch.Tensor):
                        raise RuntimeError(
                            f"Model returned invalid output type: {type(logits).__name__}\n"
                            f"Expected torch.Tensor with logits."
                        )
                    
                    if logits.shape != (batch_size, self.num_ingredients):
                        raise RuntimeError(
                            f"Model output has unexpected shape: {logits.shape}\n"
                            f"Expected: ({batch_size}, {self.num_ingredients})\n"
                            f"This indicates a model architecture mismatch."
                        )
                    
                    # Apply sigmoid activation to convert logits to probabilities [0, 1]
                    # Sigmoid is applied here rather than in the model to maintain
                    # flexibility for different loss functions during training
                    try:
                        probabilities = self.sigmoid(logits)
                    except Exception as e:
                        raise RuntimeError(
                            f"Failed to apply sigmoid activation to model outputs\n"
                            f"Logits shape: {logits.shape}\n"
                            f"Error: {str(e)}"
                        ) from e
                    
            except torch.cuda.OutOfMemoryError as e:
                raise handle_cuda_error(e, "model inference")
            except Exception as e:
                if "CUDA" in str(e) or "cuda" in str(e):
                    raise handle_cuda_error(e, "model inference")
                else:
                    raise RuntimeError(
                        f"{ERROR_MESSAGES['prediction_failed']}\n"
                        f"Input shape: {image_tensor.shape}\n"
                        f"Model device: {next(self.model.parameters()).device}\n"
                        f"Input device: {image_tensor.device}\n"
                        f"Error: {str(e)}"
                    ) from e
            
            # Process predictions for each image in the batch
            batch_predictions = []
            processing_errors = []
            
            for batch_idx in range(batch_size):
                try:
                    # Get probabilities for current image
                    image_probs = probabilities[batch_idx]  # Shape: (num_ingredients,)
                    
                    # Validate probabilities
                    if torch.isnan(image_probs).any():
                        processing_errors.append(f"Batch {batch_idx}: NaN values in predictions")
                        batch_predictions.append([])
                        continue
                    
                    if torch.isinf(image_probs).any():
                        processing_errors.append(f"Batch {batch_idx}: Infinite values in predictions")
                        batch_predictions.append([])
                        continue
                    
                    # Apply confidence threshold filtering
                    # Only keep predictions above the specified threshold
                    above_threshold_mask = image_probs >= threshold
                    above_threshold_indices = torch.nonzero(above_threshold_mask, as_tuple=True)[0]
                    above_threshold_probs = image_probs[above_threshold_indices]
                    
                    # Check if any predictions meet threshold
                    if len(above_threshold_indices) == 0:
                        # No predictions above threshold - return empty list
                        batch_predictions.append([])
                        continue
                    
                    # Sort by confidence score in descending order
                    sorted_indices = torch.argsort(above_threshold_probs, descending=True)
                    
                    # Select top-k predictions
                    top_k_limit = min(top_k, len(sorted_indices))
                    top_indices = above_threshold_indices[sorted_indices[:top_k_limit]]
                    top_probs = above_threshold_probs[sorted_indices[:top_k_limit]]
                    
                    # Convert to CPU and create prediction results
                    predictions = []
                    vocab_errors = []
                    
                    for idx, prob in zip(top_indices.cpu().numpy(), top_probs.cpu().numpy()):
                        try:
                            # Map model output index to ingredient name using vocabulary
                            ingredient_name = self.vocab_manager.get_ingredient_name(int(idx))
                            confidence_score = float(prob)
                            
                            # Validate confidence score
                            if not (0.0 <= confidence_score <= 1.0):
                                vocab_errors.append(f"Invalid confidence score: {confidence_score}")
                                continue
                            
                            predictions.append((ingredient_name, confidence_score))
                            
                        except (KeyError, ValueError) as e:
                            # Handle vocabulary lookup errors gracefully
                            vocab_errors.append(f"Index {idx}: {str(e)}")
                            continue
                    
                    # Log vocabulary errors if any
                    if vocab_errors:
                        warning_msg = f"Vocabulary lookup errors for batch {batch_idx}:\n"
                        for error in vocab_errors[:3]:  # Show first 3 errors
                            warning_msg += f"  {error}\n"
                        if len(vocab_errors) > 3:
                            warning_msg += f"  ... and {len(vocab_errors) - 3} more errors"
                        log_warning_with_context(warning_msg)
                    
                    batch_predictions.append(predictions)
                    
                except Exception as e:
                    processing_errors.append(f"Batch {batch_idx}: {str(e)}")
                    batch_predictions.append([])
            
            # Log processing errors if any
            if processing_errors:
                warning_msg = f"Prediction processing errors:\n"
                for error in processing_errors[:3]:  # Show first 3 errors
                    warning_msg += f"  {error}\n"
                if len(processing_errors) > 3:
                    warning_msg += f"  ... and {len(processing_errors) - 3} more errors"
                log_warning_with_context(warning_msg)
            
            # For single image input, return single prediction list
            # For batch input, return list of prediction lists
            if batch_size == 1:
                return batch_predictions[0]
            else:
                return batch_predictions
                
        except (TypeError, ValueError, RuntimeError, ImportError) as e:
            # Re-raise our custom errors
            raise
        except Exception as e:
            # Handle other unexpected errors during prediction
            raise RuntimeError(
                f"Unexpected error during prediction\n"
                f"Input tensor shape: {image_tensor.shape}\n"
                f"Device: {self.device}\n"
                f"Model device: {next(self.model.parameters()).device if hasattr(self.model, 'parameters') else 'unknown'}\n"
                f"Error type: {type(e).__name__}\n"
                f"Error message: {str(e)}"
            ) from e
    
    def predict_batch(self, image_batch: torch.Tensor, top_k: int = DEFAULT_TOP_K, 
                     threshold: float = DEFAULT_CONFIDENCE_THRESHOLD) -> List[List[Tuple[str, float]]]:
        """
        Batch prediction processing for multiple images.
        
        Args:
            image_batch (torch.Tensor): Batch of preprocessed image tensors 
                                      of shape (batch_size, 3, 224, 224)
            top_k (int): Maximum number of predictions per image (default: 10)
            threshold (float): Minimum confidence threshold (default: 0.05)
            
        Returns:
            List[List[Tuple[str, float]]]: List of prediction lists, one per image
                                         Each inner list contains (ingredient_name, confidence_score) tuples
                                         
        Raises:
            TypeError: If input parameters have incorrect types
            ValueError: If parameters are out of valid ranges
            RuntimeError: If batch prediction fails
        """
        # Validate batch tensor
        if not isinstance(image_batch, torch.Tensor):
            raise TypeError(
                f"image_batch must be a torch.Tensor, got {type(image_batch).__name__}"
            )
        
        if image_batch.dim() != 4:
            raise ValueError(
                f"image_batch must be 4-dimensional (batch_size, channels, height, width), "
                f"got {image_batch.dim()} dimensions"
            )
        
        batch_size = image_batch.shape[0]
        if batch_size == 0:
            raise ValueError("image_batch cannot be empty (batch_size = 0)")
        
        # Use the main predict method which already handles batches
        # This ensures consistent behavior and error handling
        predictions = self.predict(image_batch, top_k=top_k, threshold=threshold)
        
        # Ensure we always return a list of lists for batch processing
        if batch_size == 1 and isinstance(predictions, list) and len(predictions) > 0:
            # If single image, wrap in list to maintain batch format
            if isinstance(predictions[0], tuple):
                return [predictions]
        
        return predictions
    
    def get_prediction_stats(self, predictions: List[Tuple[str, float]]) -> Dict[str, Union[int, float, str]]:
        """
        Get statistics about prediction results.
        
        Args:
            predictions (List[Tuple[str, float]]): List of (ingredient_name, confidence_score) tuples
            
        Returns:
            Dict containing prediction statistics and metadata
        """
        if not predictions:
            return {
                'num_predictions': 0,
                'max_confidence': 0.0,
                'min_confidence': 0.0,
                'avg_confidence': 0.0,
                'top_prediction': None,
                'confidence_range': '0.0-0.0'
            }
        
        confidences = [score for _, score in predictions]
        ingredient_names = [name for name, _ in predictions]
        
        return {
            'num_predictions': len(predictions),
            'max_confidence': max(confidences),
            'min_confidence': min(confidences),
            'avg_confidence': sum(confidences) / len(confidences),
            'top_prediction': predictions[0][0] if predictions else None,
            'confidence_range': f"{min(confidences):.3f}-{max(confidences):.3f}",
            'unique_ingredients': len(set(ingredient_names))
        }
    
    def cleanup_gpu_memory(self):
        """
        Clean up GPU memory after predictions.
        
        This method should be called after batch processing to free up
        GPU memory for subsequent operations. Only effective when using CUDA.
        """
        if TORCH_AVAILABLE and torch.cuda.is_available() and self.device.type == 'cuda':
            torch.cuda.empty_cache()
    
    def get_engine_info(self) -> Dict[str, Union[str, int, bool]]:
        """
        Get information about the prediction engine configuration.
        
        Returns:
            Dict containing engine configuration and status
        """
        return {
            'device': str(self.device),
            'num_ingredients': self.num_ingredients,
            'model_type': type(self.model).__name__,
            'vocab_manager_type': type(self.vocab_manager).__name__,
            'cuda_available': torch.cuda.is_available() if TORCH_AVAILABLE else False,
            'model_training_mode': self.model.training if hasattr(self.model, 'training') else False,
            'default_top_k': DEFAULT_TOP_K,
            'default_threshold': DEFAULT_CONFIDENCE_THRESHOLD
        }
    
    def __repr__(self) -> str:
        """Return string representation of PredictionEngine."""
        return (
            f"PredictionEngine(device={self.device}, "
            f"ingredients={self.num_ingredients}, "
            f"model={type(self.model).__name__})"
        )
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (
            f"PredictionEngine: {self.num_ingredients} ingredients "
            f"on {self.device} device"
        )


class IngredientModel:
    """
    Main API class for ingredient inference operations.
    
    This class provides the primary interface for ingredient inference from food product images.
    It integrates all components (model loading, image preprocessing, prediction generation)
    into a single, easy-to-use API that works across multiple environments including
    Google Colab, local development, and production backends.
    
    Key features:
    - Single-time model loading during initialization for performance
    - Automatic device detection and optimization (CUDA/CPU)
    - Comprehensive error handling with descriptive messages
    - Support for both single image and batch processing
    - Structured prediction results with confidence scores
    
    Example usage:
        # Initialize with default model files at project root
        model = IngredientModel()
        
        # Or specify custom paths
        model = IngredientModel(
            model_path="./custom_model.pth",
            vocab_path="./custom_vocab.json"
        )
        
        # Make predictions
        predictions = model.predict_from_image("food_image.jpg")
        for ingredient, confidence in predictions:
            print(f"{ingredient}: {confidence:.3f}")
    """
    
    def __init__(self, 
                 model_path: str = DEFAULT_MODEL_PATH,
                 vocab_path: str = DEFAULT_VOCAB_PATH, 
                 device: Optional[str] = None):
        """
        Initialize IngredientModel with model files and device configuration with comprehensive error handling.
        
        This method performs single-time initialization of all components:
        - Device detection and selection (CUDA if available, CPU fallback)
        - Vocabulary loading and validation
        - Model architecture instantiation and weight loading
        - Component integration and validation
        
        Args:
            model_path (str): Path to PyTorch model weights file (.pth)
                            Defaults to "./ingredient_model.pth" at project root
            vocab_path (str): Path to vocabulary JSON file
                            Defaults to "./ingredient_vocab.json" at project root
            device (Optional[str]): Device preference ('cuda', 'cpu', or None for auto-detect)
                                  If None, automatically selects best available device
                                  
        Raises:
            FileNotFoundError: If model or vocabulary files are not found
            ValueError: If vocabulary format is invalid or model architecture mismatch
            RuntimeError: If model loading fails or device issues occur
            ImportError: If required dependencies are missing
            TypeError: If input parameters have incorrect types
            
        Note:
            Model loading occurs only during initialization, not during prediction calls,
            ensuring optimal performance for production use.
        """
        # Check all dependencies first with enhanced error reporting
        try:
            check_dependencies()
        except ImportError as e:
            # Add context about initialization failure
            raise ImportError(
                f"IngredientModel initialization failed due to missing dependencies:\n{str(e)}"
            ) from e
        
        # Validate input parameters with comprehensive error handling
        validate_parameter_type(model_path, "model_path", str)
        validate_string_parameter(model_path, "model_path", allow_empty=False)
        validate_parameter_type(vocab_path, "vocab_path", str)
        validate_string_parameter(vocab_path, "vocab_path", allow_empty=False)
        validate_parameter_type(device, "device", str, allow_none=True)
        
        # Store configuration
        self.model_path = model_path
        self.vocab_path = vocab_path
        self.device_preference = device
        self.model_loaded = False  # Initialize to False
        
        # Initialize components (single-time loading) with detailed error handling
        initialization_context = {
            "model_path": model_path,
            "vocab_path": vocab_path,
            "device_preference": device
        }
        
        try:
            # Step 1: Detect and configure optimal device
            try:
                self.device = ModelLoader.detect_device(device)
                initialization_context["detected_device"] = str(self.device)
            except Exception as e:
                raise create_initialization_error("device detection", e)
            
            # Step 2: Load and validate vocabulary
            try:
                ingredient_to_index, index_to_ingredient = ModelLoader.load_vocabulary(vocab_path)
                self.vocab_manager = VocabularyManager(ingredient_to_index)
                initialization_context["vocabulary_size"] = len(ingredient_to_index)
            except Exception as e:
                if isinstance(e, (FileNotFoundError, ValueError)):
                    raise  # Re-raise vocabulary-specific errors
                else:
                    raise create_initialization_error("vocabulary loading", e)
            
            # Step 3: Load model with correct architecture
            try:
                num_ingredients = len(ingredient_to_index)
                self.model = ModelLoader.load_model(model_path, num_ingredients, self.device)
                initialization_context["model_ingredients"] = num_ingredients
            except Exception as e:
                if isinstance(e, (FileNotFoundError, RuntimeError, ValueError)):
                    raise  # Re-raise model-specific errors
                else:
                    raise create_initialization_error("model loading", e)
            
            # Step 4: Initialize image preprocessor
            try:
                self.image_preprocessor = ImagePreprocessor()
            except Exception as e:
                raise create_initialization_error("image preprocessor", e)
            
            # Step 5: Initialize prediction engine
            try:
                self.prediction_engine = PredictionEngine(
                    model=self.model,
                    vocab_manager=self.vocab_manager,
                    device=self.device
                )
            except Exception as e:
                raise create_initialization_error("prediction engine", e)
            
            # Store metadata for reference
            self.num_ingredients = num_ingredients
            
            # Step 6: Validate component integration
            try:
                self._validate_initialization()
            except Exception as e:
                raise create_initialization_error("component validation", e)
            
            # Mark as successfully loaded
            self.model_loaded = True
            
            # Log successful initialization
            log_warning_with_context(
                "IngredientModel initialized successfully",
                initialization_context
            )
            
        except (FileNotFoundError, ValueError, RuntimeError, ImportError, TypeError) as e:
            # Ensure clean state if initialization fails
            self.model_loaded = False
            
            # Add initialization context to error message
            if hasattr(e, 'args') and e.args:
                enhanced_msg = f"{e.args[0]}\n\nInitialization context:\n"
                for key, value in initialization_context.items():
                    enhanced_msg += f"  {key}: {value}\n"
                
                # Create new exception with enhanced message
                new_exception = type(e)(enhanced_msg)
                new_exception.__cause__ = e.__cause__
                raise new_exception
            else:
                raise  # Re-raise as-is if we can't enhance the message
            
        except Exception as e:
            # Handle any other unexpected errors
            self.model_loaded = False
            
            error_msg = (
                f"IngredientModel initialization failed with unexpected error\n"
                f"Error type: {type(e).__name__}\n"
                f"Error message: {str(e)}\n"
                f"Initialization context:\n"
            )
            for key, value in initialization_context.items():
                error_msg += f"  {key}: {value}\n"
            
            raise RuntimeError(error_msg) from e
    
    def _validate_initialization(self) -> None:
        """
        Validate that all components are properly initialized and compatible.
        
        Raises:
            RuntimeError: If component validation fails
        """
        # Verify model is in evaluation mode
        if self.model.training:
            raise RuntimeError("Model should be in evaluation mode after loading")
        
        # Verify model and vocabulary compatibility
        model_ingredients = self.model.get_num_ingredients()
        vocab_ingredients = len(self.vocab_manager)
        
        if model_ingredients != vocab_ingredients:
            raise RuntimeError(
                f"Model and vocabulary size mismatch: "
                f"model expects {model_ingredients} ingredients, "
                f"vocabulary has {vocab_ingredients} ingredients"
            )
        
        # Verify device consistency
        model_device = next(self.model.parameters()).device
        if model_device != self.device:
            raise RuntimeError(
                f"Model device mismatch: expected {self.device}, got {model_device}"
            )
        
        # Verify vocabulary is valid
        try:
            self.vocab_manager.validate_vocabulary()
        except ValueError as e:
            raise RuntimeError(f"Vocabulary validation failed: {str(e)}") from e
    
    def get_model_info(self) -> Dict[str, Union[str, int, bool, List[str]]]:
        """
        Get comprehensive information about the loaded model and configuration.
        
        Returns:
            Dict containing model metadata, device info, and component status
            
        Raises:
            RuntimeError: If model is not properly initialized
        """
        if not self.model_loaded:
            raise RuntimeError("Model is not initialized. Call __init__ first.")
        
        # Get device information
        device_info = ModelLoader.get_device_info()
        
        # Get vocabulary statistics
        vocab_stats = self.vocab_manager.get_vocabulary_stats()
        
        # Get model architecture info
        model_arch_info = self.model.get_model_info()
        
        # Get preprocessing info
        preprocess_info = self.image_preprocessor.get_transform_info()
        
        return {
            # Model configuration
            'model_path': self.model_path,
            'vocab_path': self.vocab_path,
            'device_preference': self.device_preference,
            'actual_device': str(self.device),
            'model_loaded': self.model_loaded,
            
            # Model architecture
            'backbone': model_arch_info['backbone'],
            'pretrained_weights': model_arch_info['pretrained_weights'],
            'num_ingredients': self.num_ingredients,
            'input_size': model_arch_info['input_size'],
            
            # Vocabulary information
            'vocabulary_size': vocab_stats['total_ingredients'],
            'multilingual_support': vocab_stats['multilingual_support'],
            'language_distribution': vocab_stats['language_distribution'],
            
            # Hardware information
            'cuda_available': device_info['cuda_available'],
            'cuda_device_count': device_info['cuda_device_count'],
            'cuda_device_names': device_info['cuda_device_names'],
            
            # Preprocessing configuration
            'preprocessing_pipeline': {
                'resize_size': preprocess_info['resize_size'],
                'crop_size': preprocess_info['crop_size'],
                'normalization_mean': preprocess_info['normalization_mean'],
                'normalization_std': preprocess_info['normalization_std']
            },
            
            # Module information
            'module_version': MODULE_VERSION,
            'supported_formats': preprocess_info['supported_formats']
        }
    
    def is_initialized(self) -> bool:
        """
        Check if the model is properly initialized and ready for inference.
        
        Returns:
            bool: True if model is initialized and ready, False otherwise
        """
        return hasattr(self, 'model_loaded') and self.model_loaded
    
    def __repr__(self) -> str:
        """Return string representation of IngredientModel."""
        if self.is_initialized():
            return (
                f"IngredientModel(ingredients={self.num_ingredients}, "
                f"device={self.device}, initialized=True)"
            )
        else:
            return "IngredientModel(initialized=False)"
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        if self.is_initialized():
            return (
                f"IngredientModel: {self.num_ingredients} ingredients, "
                f"device={self.device}, ready for inference"
            )
        else:
            return "IngredientModel: not initialized"
    
    def predict_from_image(self, 
                          image_path: str, 
                          top_k: int = DEFAULT_TOP_K, 
                          threshold: float = DEFAULT_CONFIDENCE_THRESHOLD) -> List[Tuple[str, float]]:
        """
        Predict ingredients from a single image file with confidence scores and comprehensive error handling.
        
        This method integrates all inference components to provide end-to-end
        ingredient prediction from image files. It handles image loading,
        preprocessing, model inference, and result formatting with detailed
        error reporting and recovery mechanisms.
        
        Args:
            image_path (str): Path to the image file to analyze
                            Supported formats: .jpg, .jpeg, .png, .bmp, .tiff, .tif
            top_k (int): Maximum number of predictions to return (default: 10)
                       Must be positive and <= number of ingredients
            threshold (float): Minimum confidence threshold for predictions (default: 0.05)
                             Must be between 0.0 and 1.0
                             
        Returns:
            List[Tuple[str, float]]: List of (ingredient_name, confidence_score) tuples
                                   Sorted by confidence score in descending order
                                   Limited to top_k results above threshold
                                   
        Raises:
            RuntimeError: If model is not initialized
            FileNotFoundError: If image file doesn't exist
            IOError: If image cannot be loaded or processed
            TypeError: If input parameters have incorrect types
            ValueError: If parameters are out of valid ranges
            
        Example:
            model = IngredientModel()
            predictions = model.predict_from_image("food_image.jpg", top_k=5, threshold=0.1)
            
            for ingredient, confidence in predictions:
                print(f"{ingredient}: {confidence:.3f}")
        """
        # Verify model is initialized with detailed error message
        if not self.is_initialized():
            raise RuntimeError(
                "Model is not initialized. Please create a new IngredientModel instance.\n"
                f"Current state: model_loaded={getattr(self, 'model_loaded', False)}\n"
                f"This error occurs when:\n"
                f"1. Model initialization failed during __init__\n"
                f"2. Required model files are missing or corrupted\n"
                f"3. Dependencies are not properly installed"
            )
        
        # Validate input parameters with comprehensive error handling
        validate_image_file(image_path)
        validate_prediction_parameters(top_k, threshold, self.num_ingredients)
        
        # Create prediction context for error reporting
        prediction_context = {
            "image_path": image_path,
            "top_k": top_k,
            "threshold": threshold,
            "model_device": str(self.device),
            "num_ingredients": self.num_ingredients
        }
        
        try:
            # Step 1: Preprocess image with detailed error handling
            # This handles image loading, RGB conversion, resizing, cropping,
            # tensor conversion, and ImageNet normalization
            try:
                preprocessed_tensor = self.image_preprocessor.preprocess_image(image_path)
                prediction_context["preprocessing_successful"] = True
                prediction_context["tensor_shape"] = str(preprocessed_tensor.shape)
            except (FileNotFoundError, IOError, ValueError) as e:
                # Add context to preprocessing errors
                enhanced_msg = (
                    f"Image preprocessing failed: {str(e)}\n"
                    f"Image path: {image_path}\n"
                    f"Please verify the image file is valid and accessible."
                )
                raise type(e)(enhanced_msg) from e
            except Exception as e:
                raise IOError(
                    f"Unexpected error during image preprocessing: {image_path}\n"
                    f"Error type: {type(e).__name__}\n"
                    f"Error message: {str(e)}\n"
                    f"Please verify the image file is valid and try again."
                ) from e
            
            # Step 2: Generate predictions with detailed error handling
            # This handles model inference, sigmoid activation, confidence filtering,
            # top-k selection, and ingredient name mapping
            try:
                predictions = self.prediction_engine.predict(
                    image_tensor=preprocessed_tensor,
                    top_k=top_k,
                    threshold=threshold
                )
                prediction_context["prediction_successful"] = True
                prediction_context["num_predictions"] = len(predictions)
            except RuntimeError as e:
                # Add context to prediction errors
                enhanced_msg = (
                    f"Prediction generation failed: {str(e)}\n"
                    f"Image: {image_path}\n"
                    f"This may be due to:\n"
                    f"1. Model or device issues\n"
                    f"2. Insufficient memory\n"
                    f"3. Corrupted model weights\n"
                    f"Try using CPU device or reducing image size."
                )
                raise RuntimeError(enhanced_msg) from e
            except Exception as e:
                raise RuntimeError(
                    f"Unexpected error during prediction generation: {image_path}\n"
                    f"Error type: {type(e).__name__}\n"
                    f"Error message: {str(e)}\n"
                    f"Please check model integrity and try again."
                ) from e
            
            # Step 3: Validate and return results
            if not isinstance(predictions, list):
                raise RuntimeError(
                    f"Prediction engine returned invalid result type: {type(predictions).__name__}\n"
                    f"Expected list of (ingredient_name, confidence_score) tuples.\n"
                    f"This indicates a critical error in the prediction pipeline."
                )
            
            # Validate prediction format
            for i, prediction in enumerate(predictions):
                if not isinstance(prediction, tuple) or len(prediction) != 2:
                    raise RuntimeError(
                        f"Invalid prediction format at index {i}: {prediction}\n"
                        f"Expected (ingredient_name, confidence_score) tuple.\n"
                        f"This indicates a critical error in the prediction pipeline."
                    )
                
                ingredient_name, confidence_score = prediction
                if not isinstance(ingredient_name, str):
                    raise RuntimeError(
                        f"Invalid ingredient name type at index {i}: {type(ingredient_name).__name__}\n"
                        f"Expected string, got: {repr(ingredient_name)}"
                    )
                
                if not isinstance(confidence_score, (int, float)):
                    raise RuntimeError(
                        f"Invalid confidence score type at index {i}: {type(confidence_score).__name__}\n"
                        f"Expected number, got: {repr(confidence_score)}"
                    )
                
                if not (0.0 <= confidence_score <= 1.0):
                    raise RuntimeError(
                        f"Invalid confidence score range at index {i}: {confidence_score}\n"
                        f"Expected value between 0.0 and 1.0."
                    )
            
            # Log successful prediction
            if predictions:
                log_warning_with_context(
                    f"Prediction completed successfully",
                    {
                        **prediction_context,
                        "top_prediction": f"{predictions[0][0]} ({predictions[0][1]:.3f})" if predictions else "None"
                    }
                )
            
            return predictions
            
        except (RuntimeError, FileNotFoundError, IOError, TypeError, ValueError) as e:
            # Re-raise our custom errors with additional context
            if hasattr(e, 'args') and e.args:
                enhanced_msg = f"{e.args[0]}\n\nPrediction context:\n"
                for key, value in prediction_context.items():
                    enhanced_msg += f"  {key}: {value}\n"
                
                # Create new exception with enhanced message
                new_exception = type(e)(enhanced_msg)
                new_exception.__cause__ = e.__cause__
                raise new_exception
            else:
                raise  # Re-raise as-is if we can't enhance the message
            
        except Exception as e:
            # Handle unexpected errors with full context
            error_msg = (
                f"Unexpected error during image prediction\n"
                f"Error type: {type(e).__name__}\n"
                f"Error message: {str(e)}\n"
                f"Prediction context:\n"
            )
            for key, value in prediction_context.items():
                error_msg += f"  {key}: {value}\n"
            error_msg += "Please verify all inputs and model integrity."
            
            raise RuntimeError(error_msg) from e
    
    def predict_batch(self, 
                     image_paths: List[str], 
                     top_k: int = DEFAULT_TOP_K, 
                     threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
                     batch_size: int = DEFAULT_BATCH_SIZE) -> List[List[Tuple[str, float]]]:
        """
        Predict ingredients from multiple images with batch processing support.
        
        This method provides efficient batch processing for multiple images with
        configurable batch sizes to optimize memory usage. It handles automatic
        batching, memory management, and error recovery for production workloads.
        
        Args:
            image_paths (List[str]): List of paths to image files to analyze
                                   All images must exist and be in supported formats
            top_k (int): Maximum number of predictions per image (default: 10)
            threshold (float): Minimum confidence threshold for predictions (default: 0.05)
            batch_size (int): Number of images to process in each batch (default: 32)
                            Larger batches are more efficient but use more memory
                            
        Returns:
            List[List[Tuple[str, float]]]: List of prediction lists, one per input image
                                         Each inner list contains (ingredient_name, confidence_score) tuples
                                         Results maintain the same order as input image_paths
                                         
        Raises:
            RuntimeError: If model is not initialized
            ValueError: If image_paths is empty or parameters are invalid
            TypeError: If input parameters have incorrect types
            IOError: If any image cannot be loaded or processed
            
        Example:
            model = IngredientModel()
            image_files = ["food1.jpg", "food2.jpg", "food3.jpg"]
            batch_predictions = model.predict_batch(image_files, batch_size=2)
            
            for i, predictions in enumerate(batch_predictions):
                print(f"Image {i+1} ({image_files[i]}):")
                for ingredient, confidence in predictions:
                    print(f"  {ingredient}: {confidence:.3f}")
        """
        # Verify model is initialized
        if not self.is_initialized():
            raise RuntimeError(
                "Model is not initialized. Please create a new IngredientModel instance."
            )
        
        # Validate input parameters
        if not isinstance(image_paths, list):
            raise TypeError("image_paths must be a list of strings")
        
        if not image_paths:
            raise ValueError("image_paths cannot be empty")
        
        if not isinstance(top_k, int):
            raise TypeError(f"top_k must be an integer, got {type(top_k).__name__}")
        
        if not isinstance(threshold, (int, float)):
            raise TypeError(f"threshold must be a number, got {type(threshold).__name__}")
        
        if not isinstance(batch_size, int):
            raise TypeError(f"batch_size must be an integer, got {type(batch_size).__name__}")
        
        # Validate parameter ranges
        if top_k <= 0:
            raise ValueError(f"top_k must be positive, got {top_k}")
        
        if top_k > self.num_ingredients:
            raise ValueError(
                f"top_k ({top_k}) cannot exceed number of ingredients ({self.num_ingredients})"
            )
        
        if not (0.0 <= threshold <= 1.0):
            raise ValueError(f"threshold must be between 0.0 and 1.0, got {threshold}")
        
        if batch_size <= 0:
            raise ValueError(f"batch_size must be positive, got {batch_size}")
        
        # Validate all image paths
        for i, image_path in enumerate(image_paths):
            if not isinstance(image_path, str) or not image_path.strip():
                raise TypeError(f"Invalid image path at index {i}: {repr(image_path)}")
            
            if not os.path.exists(image_path):
                raise FileNotFoundError(
                    f"Image file not found at index {i}: {image_path}\n"
                    f"Current working directory: {os.getcwd()}"
                )
            
            if not self.image_preprocessor.validate_image_format(image_path):
                raise ValueError(
                    f"Unsupported image format at index {i}: {image_path}\n"
                    f"{ERROR_MESSAGES['unsupported_image_format']}"
                )
        
        try:
            # Process images in batches for memory efficiency
            all_predictions = []
            total_images = len(image_paths)
            failed_images = []
            
            # Process images in chunks of batch_size
            for batch_start in range(0, total_images, batch_size):
                batch_end = min(batch_start + batch_size, total_images)
                current_batch_paths = image_paths[batch_start:batch_end]
                current_batch_size = len(current_batch_paths)
                
                try:
                    # Step 1: Preprocess batch of images
                    # This handles loading, RGB conversion, resizing, cropping,
                    # tensor conversion, and ImageNet normalization for all images
                    batch_tensor = self.image_preprocessor.preprocess_batch(current_batch_paths)
                    
                    # Step 2: Generate batch predictions
                    # This handles model inference, sigmoid activation, confidence filtering,
                    # top-k selection, and ingredient name mapping for all images
                    batch_predictions = self.prediction_engine.predict_batch(
                        image_batch=batch_tensor,
                        top_k=top_k,
                        threshold=threshold
                    )
                    
                    # Add batch results to overall results
                    all_predictions.extend(batch_predictions)
                    
                except Exception as e:
                    # Handle batch processing errors
                    # Try to process images individually to identify specific failures
                    batch_individual_predictions = []
                    
                    for i, image_path in enumerate(current_batch_paths):
                        try:
                            # Process single image
                            single_predictions = self.predict_from_image(
                                image_path=image_path,
                                top_k=top_k,
                                threshold=threshold
                            )
                            batch_individual_predictions.append(single_predictions)
                            
                        except Exception as single_error:
                            # Record failed image
                            global_index = batch_start + i
                            failed_images.append((global_index, image_path, str(single_error)))
                            # Add empty predictions for failed image to maintain order
                            batch_individual_predictions.append([])
                    
                    # Add individual results to overall results
                    all_predictions.extend(batch_individual_predictions)
                
                # Optional: Clear CUDA cache between batches for memory management
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            
            # Check if any images failed to process
            if failed_images:
                # Create warning message but don't fail completely
                warning_msg = f"Failed to process {len(failed_images)} out of {total_images} images:\n"
                for idx, path, error in failed_images[:3]:  # Show first 3 errors
                    warning_msg += f"  [{idx}] {path}: {error}\n"
                if len(failed_images) > 3:
                    warning_msg += f"  ... and {len(failed_images) - 3} more errors\n"
                warning_msg += "Failed images have empty prediction lists in results."
                
                warnings.warn(warning_msg)
            
            # Verify result consistency
            if len(all_predictions) != total_images:
                raise RuntimeError(
                    f"Result count mismatch: expected {total_images} results, "
                    f"got {len(all_predictions)} results"
                )
            
            return all_predictions
            
        except Exception as e:
            if isinstance(e, (ValueError, TypeError, FileNotFoundError, RuntimeError)):
                raise  # Re-raise our custom errors
            else:
                # Handle unexpected errors
                error_msg = (
                    f"Batch prediction failed for {len(image_paths)} images\n"
                    f"Batch size: {batch_size}\n"
                    f"Error: {str(e)}"
                )
                raise RuntimeError(error_msg) from e
    
    def get_batch_processing_info(self) -> Dict[str, Union[int, str, bool]]:
        """
        Get information about batch processing capabilities and recommendations.
        
        Returns:
            Dict containing batch processing configuration and recommendations
        """
        if not self.is_initialized():
            return {
                'model_initialized': False,
                'batch_processing_available': False
            }
        
        # Get device memory info for batch size recommendations
        device_info = ModelLoader.get_device_info()
        
        # Estimate memory usage and recommend batch sizes
        if device_info['cuda_available']:
            # CUDA device - can handle larger batches
            recommended_batch_size = 32
            max_recommended_batch_size = 64
            memory_efficient = True
        else:
            # CPU device - smaller batches recommended
            recommended_batch_size = 8
            max_recommended_batch_size = 16
            memory_efficient = False
        
        return {
            'model_initialized': True,
            'batch_processing_available': True,
            'device': str(self.device),
            'cuda_available': device_info['cuda_available'],
            'recommended_batch_size': recommended_batch_size,
            'max_recommended_batch_size': max_recommended_batch_size,
            'memory_efficient': memory_efficient,
            'default_batch_size': DEFAULT_BATCH_SIZE,
            'supported_image_formats': list(SUPPORTED_IMAGE_FORMATS),
            'automatic_memory_management': torch.cuda.is_available(),
            'error_recovery': True,  # Individual image fallback on batch errors
            'maintains_order': True   # Results maintain input order
        }


# Module initialization
if __name__ == "__main__":
    # Check dependencies when module is run directly
    try:
        check_dependencies()
        print("✓ All dependencies are available")
        print("\nModule Information:")
        info = get_module_info()
        for key, value in info.items():
            print(f"  {key}: {value}")
    except ImportError as e:
        print("✗ Dependency check failed:")
        print(e)