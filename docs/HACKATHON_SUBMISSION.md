# Safe Plate: Portfolio-Ready Demo Notes

## What Judges Can Verify

- Manual text analysis works through the same backend contract as image analysis.
- Ingredient list submissions work without OCR or Gemini.
- Image analysis uses a model-first pipeline and falls back to OCR when the model is unavailable or does not satisfy the confidence policy.
- Gemini is used only for enrichment of unknown ingredients and the app reports degraded behavior when it is unavailable.
- Preferences and history are persisted for a local profile in SQLite.

## Demo Flow

1. Set dietary preferences such as `Vegan` and `Peanuts`.
2. Analyze a manual ingredient list to show the text/ingredients contract path.
3. Upload a product label image to show OCR preview and backend image analysis.
4. Open scan history to show stable IDs, timestamps, and persisted results.
5. Open backend health to show database, OCR, model, and Gemini status.

## Technical Highlights

- FastAPI backend with a single normalized analysis contract
- React/Vite frontend with explicit submission modes
- SQLite-backed persistence for local profile preferences and scan history
- ResNet50-based image model loaded from a local artifact
- OCR preview endpoint plus OCR fallback for image analysis
- Gemini enrichment for unknown ingredients when configured

## Honest Constraints

- The app is local-profile only; it does not implement authentication.
- OCR and Gemini can degrade depending on environment configuration.
- The image model is only used when its predictions satisfy the configured confidence policy.
