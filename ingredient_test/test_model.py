import torch
from ingredient_inference import IngredientModel

def main():
    model = IngredientModel(
        model_path="ingredient_model.pth",
        vocab_path="ingredient_vocab.json",
        device="cuda" if torch.cuda.is_available() else "cpu"
    )

    image_path = "test_image.jpg"  # change if needed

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
