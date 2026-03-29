# Safe Plate Image Model

## Model Summary

- Backbone: `ResNet50`
- Pretrained weights: `ImageNet1K_V2`
- Local weight artifact: `ingredient_test/ingredient_model.pth`
- Vocabulary file: `ingredient_test/ingredient_vocab.json`
- Inference wrapper: `ingredient_test/ingredient_inference.py`

The backend loads the model through `backend/app/services/ingredient_model_service.py` and uses it as the first stage of the image analysis pipeline.

## Runtime Policy

When a user submits an image for full analysis:

1. The backend attempts model inference first.
2. Predictions are accepted only if they satisfy the configured policy:
   - `top_k = 15`
   - per-prediction threshold `>= 0.10`
   - at least `3` predictions survive thresholding
3. If that policy fails, the backend falls back to OCR.
4. Gemini is then used only for unknown ingredient enrichment when available.

## Artifact Locations

- Weights: `ingredient_test/ingredient_model.pth`
- Vocabulary: `ingredient_test/ingredient_vocab.json`
- Sample image: `ingredient_test/test_img.png`
- Standalone smoke script: `ingredient_test/test_model.py`

## Example Local Inference

After installing backend dependencies with PyTorch and Torchvision:

```bash
cd ingredient_test
python test_model.py
```

## Limitations

- The model is optional at runtime; the app degrades to OCR if it is unavailable.
- The model predicts ingredient candidates directly from label imagery, so poor crop quality or non-ingredient packaging shots reduce usefulness.
- The confidence policy is intentionally conservative to avoid low-quality model output replacing better OCR results.
