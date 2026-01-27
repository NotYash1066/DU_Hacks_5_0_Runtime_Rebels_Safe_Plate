# 🛡️ Codebase Analysis Report

## 🚨 Critical Security Issues

### 1. Exposed API Credentials
**Severity: CRITICAL**
The `backend/.env` file is currently tracked in the git repository and contains a live Google Gemini API Key.
*   **Location:** `backend/.env`
*   **Evidence:** File is visible in `git ls-files` and contains `GEMINI_API_KEY=AIzaSyCPeu...`.
*   **Recommendation:**
    1.  **Revoke this key immediately** in the Google Cloud Console.
    2.  Remove `backend/.env` from git tracking (`git rm --cached backend/.env`).
    3.  Ensure `.gitignore` effectively blocks this file (it is listed, but was likely force-added).

### 2. Permissive CORS Configuration
**Severity: HIGH**
The backend API allows Cross-Origin Resource Sharing (CORS) from **any origin** (`*`).
*   **Location:** `backend/app/main.py`
*   **Evidence:** `allow_origins=["*"]`
*   **Risk:** Malicious websites could make authenticated requests to your backend if you later add authentication (cookies/headers).
*   **Recommendation:** Restrict `allow_origins` to specific domains (e.g., `http://localhost:5173`, `https://your-production-url.com`).

---

## ⚡ Performance Optimizations

### 1. Blocking Synchronous Calls in Async Endpoints
**Severity: HIGH**
The `extract_text_from_image` endpoint is defined as `async def`, but it calls synchronous, CPU-intensive functions directly.
*   **Location:** `backend/app/main.py` -> `backend/app/services/ocr_service.py`
*   **Issue:** `pytesseract.image_to_string` blocks the entire Python event loop. During OCR processing (which can take seconds), **no other requests can be handled**.
*   **Recommendation:**
    *   Run blocking calls in a threadpool:
        ```python
        from fastapi.concurrency import run_in_threadpool
        extracted_text = await run_in_threadpool(ocr_service.extract_text, request.image_base64)
        ```
    *   Or change the endpoint definition to `def` (instead of `async def`) to let FastAPI handle the threading automatically.

### 2. Heavy ML Dependencies
**Observation:**
The project loads a PyTorch model (`IngredientModelService`) at startup.
*   **Impact:** Increases memory footprint and startup time.
*   **Status:** Currently optimized correctly by loading once at startup (Global Singleton in `main.py`).
*   **Note:** Ensure the server has enough RAM (approx 2GB+) to handle both PyTorch and the FastAPI app.

---

## 🧩 Unimplemented / Incomplete Features

### 1. AI Service Rate Limiting/Quota Management
**Status:** **BROKEN**
*   The AI Service (`backend/app/services/ai_service.py`) handles retries but fails gracefully if the API key is invalid or quota is exceeded.
*   **Current State:** The provided API key in the repo is likely revoked or flagged, causing `403` errors in tests (`test_ai_correction.py`).
*   **Recommendation:** Implement a robust fallback that does not depend on the AI service if it fails consistently (currently it falls back to a basic heuristic, which is good).

### 2. Frontend "Mock" vs Real
**Status:** **RESOLVED**
*   Previous documentation referred to OCR as a "mock".
*   **Verified:** It is now a real implementation using `tesseract.js` (frontend) and `pytesseract` (backend).
*   **Note:** The backend has a hidden feature: `IngredientModelService` (PyTorch) which attempts to predict ingredients *before* falling back to OCR. This is a powerful feature that was under-documented.

---

## 📋 Code Quality Notes

*   **No TODOs:** The codebase is surprisingly free of `TODO` or `FIXME` comments.
*   **Testing:** Property-based testing is set up in `backend/tests/property`, which is excellent for robustness.
*   **Type Hinting:** Most Python code is well-typed, but we found a missing `List` import in `ai_service.py` (which we fixed).

## ✅ Action Plan
1.  **Security:** Revoke and rotate the API Key. Remove `.env` from git.
2.  **Performance:** Refactor `ocr_service` calls to be non-blocking.
3.  **Documentation:** Update docs to mention the PyTorch Ingredient Model.
