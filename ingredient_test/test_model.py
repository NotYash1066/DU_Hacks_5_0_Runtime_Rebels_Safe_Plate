import torch
import os
from pathlib import Path
from ingredient_inference import IngredientModel

def main():
    # Get the directory where this script is located
    script_dir = Path(__file__).parent
    
    model = IngredientModel(
        model_path=str(script_dir / "ingredient_model.pth"),
        vocab_path=str(script_dir / "ingredient_vocab.json"),
        device="cuda" if torch.cuda.is_available() else "cpu"
    )

    image_path = str(script_dir / "test_img.png")  # change if needed

    predictions = model.predict_from_image(
        image_path=image_path,
        top_k=10,
        threshold=0.05
    )

    print("\nPredicted ingredients:\n")
    for ing, conf in predictions:
        print(f"{ing:30s} {conf:.3f}")

if __name__ == "__main__":
    main()
