# 🍽️ Safe Plate: AI-Powered Food Intelligence
> **"Know what's in your food, before it's on your plate."**

## 🚨 The Problem
Modern food labels are a maze of scientific jargon, hidden sugars, and vague additives.
*   **"Dextrose"**, **"Maltodextrin"**, **"Barley Malt"**—would you know these are all sugar?
*   People with allergies risk their health on tiny print.
*   Consumers want to eat healthy but don't have a PhD in food science.

## 💡 The Solution
**Safe Plate** is your personal food safety assistant. Snap a picture of any ingredient list, and our AI instantly decodes it into simple, actionable health insights.

### ✨ Key Features (Implemented & Working)
*   **📸 Instant OCR Analysis**: Works on-device (browser) or via our robust backend pipeline. Just point and shoot.
*   **🔍 The "Sugar Detective"**: We don't just find "Sugar". We detect **20+ hidden sugar aliases** and calculate a "Sugar Severity" score.
*   **🛡️ Allergen Shield**: Custom alerts for Vegan, Gluten-Free, Nut-Free, and more.
*   **🚦 Traffic Light System**: Every ingredient is classified:
    *   🟥 **Avoid**: Harmful additives, high fructose corn syrup.
    *   🟨 **Caution**: Processed ingredients, hidden sugars.
    *   🟩 **Safe**: Natural, whole food ingredients.
*   **🧠 AI-Powered "Typos-B-Gone"**: OCR isn't perfect, so our AI is. It auto-corrects "c0rn syrup" to "Corn Syrup" and identifies unknown ingredients using **Google Gemini Flash**.

---

## ⚙️ Technical Highlights (For the Judges)
We didn't just build a wrapper; we built a robust engineering solution.

### 1. Hybrid OCR Architecture 🏗️
We implemented a **dual-layer OCR strategy** for maximum reliability:
*   **Frontend**: Client-side OCR using `tesseract.js` for instant feedback and privacy.
*   **Backend**: A heavy-lifting fallback using `pytesseract` + `OpenCV` image preprocessing (adaptive thresholding, noise reduction) to handle blurry or low-light photos.

### 2. Intelligent AI Pipeline 🤖
*   **Vision Model (ResNet50)**: A custom fine-tuned ResNet50 model trained on the OpenFoodFacts global dataset (2,600+ labeled images). It performs direct visual recognition of ingredient lists before falling back to standard OCR.
*   **NLP Model (Gemini Flash)**: Handles semantic understanding and correction of OCR text.
*   **Resilience**: Custom retry logic with exponential backoff.
*   **Batch Processing**: Ingredients are analyzed in parallel to minimize latency.

### 3. Engineering Excellence 🧪
*   **Property-Based Testing**: We use `Hypothesis` (Python) and `fast-check` principles to test thousands of edge cases automatically.
*   **Architecture**: Modular **FastAPI** backend + **React/Vite** frontend.
*   **Data**: Static databases for speed + AI for coverage.

---

## 📱 Demo Flow
1.  **User Preferences**: Select "Vegan" and "Peanut Allergy".
2.  **Scan**: Upload a photo of a soda can label.
3.  **Process**:
    *   OCR extracts text: *"H!gh Fruct0se C0rn Syrvp, Water, Red 40"*
    *   AI Corrects: *"High Fructose Corn Syrup, Water, Red 40"*
    *   Analyzer flags:
        *   **High Fructose Corn Syrup**: 🟥 (Sugar Severity: HIGH)
        *   **Red 40**: 🟥 (Artificial Color)
        *   **Water**: 🟩 (Safe)
4.  **Result**:
    *   **Health Score**: 35/100 📉
    *   **Warning**: "Contains High Intensity Sweeteners & Artificial Colors"
    *   **Alert**: "Safe for Peanuts, but NOT Healthy."

---

## 🚀 Future Roadmap
*   **AR Overlay**: Live camera view that highlights ingredients in real-time.
*   **Barcode Scanning**: Integration with OpenFoodFacts API.
*   **Community Database**: Crowdsourced ingredient ratings.
