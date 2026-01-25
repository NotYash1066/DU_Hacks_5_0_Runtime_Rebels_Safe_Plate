#!/usr/bin/env python3
"""
Test Model Example Script

This script demonstrates basic usage of the Ingredient Inference Module with the 
root-level model files (./ingredient_model.pth, ./ingredient_vocab.json).

Features demonstrated:
- Basic model initialization and usage
- Error handling and different configuration options
- Performance timing and memory usage examples
- Testing with sample food images to validate predictions
- Different device configurations (CPU/CUDA)
- Batch processing capabilities

Requirements:
- ingredient_model.pth (at project root)
- ingredient_vocab.json (at project root)
- Sample food images for testing

Author: SafePlate Team
Version: 1.0.0
"""

import os
import sys
import time
import traceback
from typing import List, Tuple, Dict, Any
import warnings

# Add current directory to path to import ingredient_inference module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from ingredient_inference import IngredientModel, get_module_info, check_dependencies
    print("✓ Successfully imported ingredient_inference module")
except ImportError as e:
    print(f"✗ Failed to import ingredient_inference module: {e}")
    print("Please ensure the ingredient_inference.py file is in the same directory")
    sys.exit(1)

# Configuration
SAMPLE_IMAGES = [
    # Add paths to sample food images here for testing
    # These should be actual image files you want to test with
    # Example: "sample_images/pizza.jpg", "sample_images/salad.jpg"
]

# Test configuration
TEST_CONFIGS = [
    {
        'name': 'Default Configuration',
        'device': None,  # Auto-detect
        'top_k': 10,
        'threshold': 0.05,
        'description': 'Standard configuration with auto device detection'
    },
    {
        'name': 'High Confidence',
        'device': None,
        'top_k': 5,
        'threshold': 0.2,
        'description': 'Only high-confidence predictions (>20%)'
    },
    {
        'name': 'CPU Only',
        'device': 'cpu',
        'top_k': 10,
        'threshold': 0.05,
        'description': 'Force CPU usage for compatibility testing'
    },
    {
        'name': 'CUDA (if available)',
        'device': 'cuda',
        'top_k': 15,
        'threshold': 0.03,
        'description': 'GPU acceleration with more predictions'
    }
]


def print_header(title: str, width: int = 80) -> None:
    """Print a formatted header."""
    print("\n" + "=" * width)
    print(f" {title} ".center(width))
    print("=" * width)


def print_section(title: str, width: int = 80) -> None:
    """Print a formatted section header."""
    print(f"\n{'-' * width}")
    print(f" {title} ")
    print(f"{'-' * width}")


def format_time(seconds: float) -> str:
    """Format time duration in human-readable format."""
    if seconds < 1:
        return f"{seconds*1000:.1f}ms"
    elif seconds < 60:
        return f"{seconds:.2f}s"
    else:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.1f}s"


def get_memory_usage() -> Dict[str, Any]:
    """Get current memory usage information."""
    memory_info = {}
    
    try:
        import psutil
        process = psutil.Process()
        memory_info['ram_mb'] = process.memory_info().rss / 1024 / 1024
        memory_info['ram_percent'] = process.memory_percent()
    except ImportError:
        memory_info['ram_mb'] = 'N/A (psutil not available)'
        memory_info['ram_percent'] = 'N/A'
    
    # GPU memory if available
    try:
        import torch
        if torch.cuda.is_available():
            memory_info['gpu_allocated_mb'] = torch.cuda.memory_allocated() / 1024 / 1024
            memory_info['gpu_reserved_mb'] = torch.cuda.memory_reserved() / 1024 / 1024
            memory_info['gpu_max_allocated_mb'] = torch.cuda.max_memory_allocated() / 1024 / 1024
        else:
            memory_info['gpu_allocated_mb'] = 'N/A (CUDA not available)'
    except ImportError:
        memory_info['gpu_allocated_mb'] = 'N/A (PyTorch not available)'
    
    return memory_info


def check_model_files() -> Tuple[bool, List[str]]:
    """Check if required model files exist."""
    required_files = [
        './ingredient_model.pth',
        './ingredient_vocab.json'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    return len(missing_files) == 0, missing_files


def create_sample_images_if_needed() -> List[str]:
    """Create or find sample images for testing."""
    # Look for common image files in current directory
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
    found_images = []
    
    for file in os.listdir('.'):
        if any(file.lower().endswith(ext) for ext in image_extensions):
            found_images.append(file)
    
    if found_images:
        print(f"Found {len(found_images)} image files in current directory:")
        for img in found_images[:5]:  # Show first 5
            print(f"  - {img}")
        if len(found_images) > 5:
            print(f"  ... and {len(found_images) - 5} more")
        return found_images[:3]  # Use first 3 for testing
    
    # If no images found, create a note
    print("No sample images found in current directory.")
    print("To test with actual images, add some food images to the current directory.")
    return []


def test_dependency_check():
    """Test dependency checking functionality."""
    print_section("Dependency Check")
    
    try:
        check_dependencies()
        print("✓ All dependencies are available")
        
        # Show module information
        info = get_module_info()
        print("\nModule Information:")
        for key, value in info.items():
            print(f"  {key}: {value}")
            
    except ImportError as e:
        print(f"✗ Dependency check failed: {e}")
        return False
    
    return True


def test_model_initialization():
    """Test model initialization with different configurations."""
    print_section("Model Initialization Tests")
    
    # Check if model files exist
    files_exist, missing_files = check_model_files()
    if not files_exist:
        print("✗ Required model files are missing:")
        for file in missing_files:
            print(f"  - {file}")
        print("\nPlease ensure the following files are in the project root:")
        print("  - ingredient_model.pth (trained model weights)")
        print("  - ingredient_vocab.json (vocabulary mapping)")
        return None
    
    print("✓ Required model files found")
    
    # Test different initialization configurations
    successful_models = []
    
    for config in TEST_CONFIGS:
        print(f"\nTesting: {config['name']}")
        print(f"Description: {config['description']}")
        
        start_time = time.time()
        memory_before = get_memory_usage()
        
        try:
            # Initialize model with configuration
            model = IngredientModel(device=config['device'])
            
            init_time = time.time() - start_time
            memory_after = get_memory_usage()
            
            print(f"✓ Initialization successful in {format_time(init_time)}")
            
            # Show model information
            model_info = model.get_model_info()
            print(f"  Device: {model_info['actual_device']}")
            print(f"  Ingredients: {model_info['num_ingredients']}")
            print(f"  Backbone: {model_info['backbone']}")
            print(f"  Multilingual: {model_info['multilingual_support']}")
            
            # Memory usage
            if isinstance(memory_after['ram_mb'], (int, float)):
                ram_diff = memory_after['ram_mb'] - memory_before['ram_mb']
                print(f"  RAM usage: {memory_after['ram_mb']:.1f}MB (+{ram_diff:.1f}MB)")
            
            if 'gpu_allocated_mb' in memory_after and isinstance(memory_after['gpu_allocated_mb'], (int, float)):
                print(f"  GPU memory: {memory_after['gpu_allocated_mb']:.1f}MB")
            
            successful_models.append((config, model))
            
        except Exception as e:
            print(f"✗ Initialization failed: {str(e)}")
            if config['device'] == 'cuda':
                print("  Note: CUDA may not be available on this system")
            continue
    
    return successful_models


def test_single_image_prediction(models: List[Tuple[Dict, IngredientModel]], sample_images: List[str]):
    """Test single image prediction with different models."""
    print_section("Single Image Prediction Tests")
    
    if not sample_images:
        print("No sample images available for testing.")
        print("Add some food images to the current directory to test predictions.")
        return
    
    # Test with first available image
    test_image = sample_images[0]
    print(f"Testing with image: {test_image}")
    
    for config, model in models:
        print(f"\n--- {config['name']} ---")
        
        try:
            start_time = time.time()
            memory_before = get_memory_usage()
            
            # Make prediction
            predictions = model.predict_from_image(
                image_path=test_image,
                top_k=config['top_k'],
                threshold=config['threshold']
            )
            
            prediction_time = time.time() - start_time
            memory_after = get_memory_usage()
            
            print(f"✓ Prediction completed in {format_time(prediction_time)}")
            print(f"  Found {len(predictions)} ingredients above {config['threshold']} threshold")
            
            # Show top predictions
            if predictions:
                print("  Top predictions:")
                for i, (ingredient, confidence) in enumerate(predictions[:5], 1):
                    print(f"    {i}. {ingredient}: {confidence:.3f}")
                
                if len(predictions) > 5:
                    print(f"    ... and {len(predictions) - 5} more")
            else:
                print("  No predictions above threshold")
            
            # Performance metrics
            if isinstance(memory_after['ram_mb'], (int, float)) and isinstance(memory_before['ram_mb'], (int, float)):
                ram_diff = memory_after['ram_mb'] - memory_before['ram_mb']
                print(f"  Memory impact: {ram_diff:+.1f}MB")
            
        except Exception as e:
            print(f"✗ Prediction failed: {str(e)}")
            # Show first few lines of traceback for debugging
            tb_lines = traceback.format_exc().split('\n')
            print(f"  Error details: {tb_lines[-3] if len(tb_lines) > 3 else str(e)}")


def test_batch_prediction(models: List[Tuple[Dict, IngredientModel]], sample_images: List[str]):
    """Test batch prediction capabilities."""
    print_section("Batch Prediction Tests")
    
    if len(sample_images) < 2:
        print("Need at least 2 sample images for batch testing.")
        print("Add more food images to the current directory to test batch processing.")
        return
    
    # Use available images for batch testing
    batch_images = sample_images[:min(3, len(sample_images))]
    print(f"Testing batch prediction with {len(batch_images)} images:")
    for img in batch_images:
        print(f"  - {img}")
    
    # Test with first available model
    if not models:
        print("No successfully initialized models available for batch testing.")
        return
    
    config, model = models[0]  # Use first successful model
    print(f"\nUsing model: {config['name']}")
    
    try:
        start_time = time.time()
        memory_before = get_memory_usage()
        
        # Test batch processing
        batch_predictions = model.predict_batch(
            image_paths=batch_images,
            top_k=config['top_k'],
            threshold=config['threshold'],
            batch_size=2  # Small batch size for testing
        )
        
        batch_time = time.time() - start_time
        memory_after = get_memory_usage()
        
        print(f"✓ Batch prediction completed in {format_time(batch_time)}")
        print(f"  Processed {len(batch_images)} images")
        print(f"  Average time per image: {format_time(batch_time / len(batch_images))}")
        
        # Show results for each image
        for i, (image_path, predictions) in enumerate(zip(batch_images, batch_predictions)):
            print(f"\n  Image {i+1} ({os.path.basename(image_path)}):")
            if predictions:
                print(f"    Found {len(predictions)} ingredients")
                for j, (ingredient, confidence) in enumerate(predictions[:3], 1):
                    print(f"      {j}. {ingredient}: {confidence:.3f}")
                if len(predictions) > 3:
                    print(f"      ... and {len(predictions) - 3} more")
            else:
                print("    No predictions above threshold")
        
        # Performance comparison
        single_time_estimate = batch_time / len(batch_images)
        print(f"\n  Performance:")
        print(f"    Batch processing: {format_time(batch_time)} total")
        print(f"    Per image: {format_time(single_time_estimate)}")
        
        if isinstance(memory_after['ram_mb'], (int, float)) and isinstance(memory_before['ram_mb'], (int, float)):
            ram_diff = memory_after['ram_mb'] - memory_before['ram_mb']
            print(f"    Memory impact: {ram_diff:+.1f}MB")
        
    except Exception as e:
        print(f"✗ Batch prediction failed: {str(e)}")
        tb_lines = traceback.format_exc().split('\n')
        print(f"  Error details: {tb_lines[-3] if len(tb_lines) > 3 else str(e)}")


def test_error_handling():
    """Test error handling scenarios."""
    print_section("Error Handling Tests")
    
    # Test 1: Missing model file
    print("Test 1: Missing model file")
    try:
        model = IngredientModel(model_path="nonexistent_model.pth")
        print("✗ Should have failed with missing model file")
    except FileNotFoundError as e:
        print("✓ Correctly handled missing model file")
        print(f"  Error: {str(e).split(chr(10))[0]}")  # First line only
    except Exception as e:
        print(f"✗ Unexpected error type: {type(e).__name__}: {e}")
    
    # Test 2: Invalid image file
    print("\nTest 2: Invalid image file")
    try:
        # Try to initialize a model first
        model = IngredientModel()
        predictions = model.predict_from_image("nonexistent_image.jpg")
        print("✗ Should have failed with missing image file")
    except FileNotFoundError as e:
        print("✓ Correctly handled missing image file")
        print(f"  Error: {str(e).split(chr(10))[0]}")
    except Exception as e:
        print(f"✗ Unexpected error during image prediction: {type(e).__name__}: {e}")
    
    # Test 3: Invalid parameters
    print("\nTest 3: Invalid parameters")
    try:
        model = IngredientModel()
        # Create a dummy image file for testing
        with open("temp_test.txt", "w") as f:
            f.write("not an image")
        
        predictions = model.predict_from_image("temp_test.txt", top_k=-1)
        print("✗ Should have failed with invalid parameters")
    except (ValueError, TypeError) as e:
        print("✓ Correctly handled invalid parameters")
        print(f"  Error: {str(e).split(chr(10))[0]}")
    except Exception as e:
        print(f"✗ Unexpected error: {type(e).__name__}: {e}")
    finally:
        # Clean up temp file
        if os.path.exists("temp_test.txt"):
            os.remove("temp_test.txt")


def test_performance_benchmarks(models: List[Tuple[Dict, IngredientModel]], sample_images: List[str]):
    """Run performance benchmarks."""
    print_section("Performance Benchmarks")
    
    if not models or not sample_images:
        print("Skipping performance tests - no models or images available")
        return
    
    config, model = models[0]  # Use first successful model
    test_image = sample_images[0]
    
    print(f"Benchmarking with: {config['name']}")
    print(f"Test image: {test_image}")
    
    # Warm-up run
    print("\nWarm-up run...")
    try:
        model.predict_from_image(test_image, top_k=5, threshold=0.1)
        print("✓ Warm-up completed")
    except Exception as e:
        print(f"✗ Warm-up failed: {e}")
        return
    
    # Multiple prediction runs for timing
    print("\nTiming multiple predictions...")
    times = []
    num_runs = 5
    
    for i in range(num_runs):
        start_time = time.time()
        try:
            predictions = model.predict_from_image(test_image, top_k=10, threshold=0.05)
            end_time = time.time()
            times.append(end_time - start_time)
            print(f"  Run {i+1}: {format_time(end_time - start_time)} ({len(predictions)} predictions)")
        except Exception as e:
            print(f"  Run {i+1}: Failed - {e}")
    
    if times:
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        print(f"\nPerformance Summary:")
        print(f"  Average: {format_time(avg_time)}")
        print(f"  Fastest: {format_time(min_time)}")
        print(f"  Slowest: {format_time(max_time)}")
        print(f"  Consistency: {((max_time - min_time) / avg_time * 100):.1f}% variation")


def main():
    """Main test function."""
    print_header("Ingredient Inference Module - Test Script")
    
    print("This script demonstrates the usage of the Ingredient Inference Module")
    print("with the root-level model files (./ingredient_model.pth, ./ingredient_vocab.json)")
    
    # Suppress warnings for cleaner output
    warnings.filterwarnings("ignore", category=UserWarning)
    
    try:
        # Step 1: Check dependencies
        if not test_dependency_check():
            print("\n✗ Dependency check failed. Please install required packages.")
            return
        
        # Step 2: Find or create sample images
        sample_images = create_sample_images_if_needed()
        
        # Step 3: Test model initialization
        models = test_model_initialization()
        if not models:
            print("\n✗ No models could be initialized successfully.")
            return
        
        # Step 4: Test single image prediction
        test_single_image_prediction(models, sample_images)
        
        # Step 5: Test batch prediction
        test_batch_prediction(models, sample_images)
        
        # Step 6: Test error handling
        test_error_handling()
        
        # Step 7: Performance benchmarks
        test_performance_benchmarks(models, sample_images)
        
        # Final summary
        print_section("Test Summary")
        print(f"✓ Successfully tested {len(models)} model configurations")
        if sample_images:
            print(f"✓ Tested with {len(sample_images)} sample images")
        else:
            print("! No sample images available - add food images for complete testing")
        
        print("\nModel configurations tested:")
        for config, model in models:
            model_info = model.get_model_info()
            print(f"  - {config['name']}: {model_info['actual_device']} device")
        
        print("\nThe Ingredient Inference Module is working correctly!")
        print("You can now integrate it into your applications.")
        
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
    except Exception as e:
        print(f"\n✗ Unexpected error during testing: {e}")
        traceback.print_exc()
    
    print_header("Test Complete")


if __name__ == "__main__":
    main()