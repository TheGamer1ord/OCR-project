# OCR Translator

Local desktop app **and** a **Chrome/Edge browser extension** that OCR Japanese text, translate to English, and **draw the translation on the image itself**.

## Browser extension (Japanese → English)

See **[`extension/README.md`](extension/README.md)** for full details.

1. Open `chrome://extensions` or `edge://extensions`
2. Enable **Developer mode**
3. **Load unpacked** → select `i:\OCR project\extension`
4. Right‑click any image → **OCR Translate Japanese → English (overlay)**

Or use the popup to upload an image, overlay English, and save a PNG.

---

## Desktop app (multi-language)

A desktop app that runs **entirely on your machine**. It detects text in images with OCR, translates it, and **overlays the translated text** on top of the original — covering the source text with a matched background fill.

## Features

- **Local OCR** — EasyOCR runs on your CPU/GPU; no cloud OCR required
- **Translation** — Offline via Argos Translate, with online fallback (Google) when needed
- **Smart overlay** — Samples background color, fills the text region, and fits translated text inside the original bounding box
- **20+ languages** — English, Spanish, French, German, Chinese, Japanese, Korean, Arabic, and more

## Requirements

- Python 3.10+
- Windows, macOS, or Linux

## Setup

```bash
cd "i:\OCR project"
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

On first run, EasyOCR downloads language models (~100–200 MB per language). This happens automatically.

### Offline translation packs (optional)

For fully offline translation, language pairs are installed on first use when **"Prefer offline translation"** is checked. You can also pre-install pairs:

```python
from src.translator import OfflineTranslator

t = OfflineTranslator()
t.install_language_pair("en", "es")  # English → Spanish
```

## Run

### VS Code (recommended)

1. Open the folder in VS Code: **File → Open Folder** → `i:\OCR project`
   - Or open the workspace file: **`OCR-Translator.code-workspace`**
2. Install recommended extensions when prompted (Python, Pylance, debugpy)
3. Select the interpreter: **Ctrl+Shift+P** → `Python: Select Interpreter` → `.\venv\Scripts\python.exe`
4. Run the app:
   - **F5** — debug with breakpoints (`OCR Translator App` launch config)
   - **Ctrl+Shift+B** — run via build task
   - **Terminal → Run Task → Run OCR Translator**

First-time setup task: **Terminal → Run Task → Setup: Create venv & install deps**

### Command line

```bash
python main.py
```

Or double-click **`run.bat`** on Windows.

## How to use

1. Click **Open Image** and select a screenshot, photo, or document image
2. Choose the **OCR Language** (language of text in the image)
3. Choose **Translate to** (target language)
4. Click **Translate & Overlay**
5. Review the result on the right panel; use **Save Result** to export

The bottom panel shows detected text and translations side by side.

## How it works

```
Image → EasyOCR (bounding boxes + text)
      → Translator (offline Argos or online Google)
      → Overlay renderer (fill background + draw translated text)
      → Output image
```

## Tips

- Match **OCR Language** to the text in your image for best detection
- For manga/comics/screenshots with mixed languages, run OCR with the dominant language
- Uncheck **Prefer offline translation** if you don't have the Argos language pair installed
- GPU acceleration: set `gpu=True` in `OCREngine` if you have CUDA

## Project structure

```
OCR project/
├── main.py                 # Entry point
├── requirements.txt
├── README.md
└── src/
    ├── app.py              # Desktop GUI
    ├── ocr_engine.py       # EasyOCR wrapper
    ├── translator.py       # Offline + online translation
    └── overlay_renderer.py # Text overlay rendering
```
