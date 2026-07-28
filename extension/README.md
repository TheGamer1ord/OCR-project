# Browser Extension: JP → EN OCR Overlay

Chrome / Edge extension that runs **Japanese OCR**, translates to **English**, and **draws the translation on the image itself**.

## Features

- **Right‑click any image** → `OCR Translate Japanese → English (overlay)`
- Replaces the page image with the overlaid result
- **Popup**: upload an image, preview original vs overlay, save PNG
- OCR runs locally in the browser (Tesseract.js + Japanese model)
- Translation uses MyMemory (`ja|en`) — needs internet

## Install (Chrome or Edge)

1. Open `chrome://extensions` (or `edge://extensions`)
2. Turn on **Developer mode**
3. Click **Load unpacked**
4. Select this folder:

```
i:\OCR project\extension
```

5. Pin the extension if you want quick access to the popup

## How to use

### On a webpage

1. Find an image with Japanese text
2. Right‑click the image
3. Choose **OCR Translate Japanese → English (overlay)**
4. Wait for OCR + translation (first run is slower while the JP model loads)
5. The image on the page is replaced with the English overlay

### From the popup

1. Click the extension icon
2. Drop / choose an image
3. Click **Translate & Overlay**
4. Click **Save PNG** to download

## Notes

- Works best on clear screenshots / manga panels / UI text
- Very stylized fonts or tiny text may OCR poorly
- If a site blocks image access, try downloading the image and using the popup
- Translation requires network access to `api.mymemory.translated.net`

## Folder layout

```
extension/
├── manifest.json
├── background.js
├── content.js
├── popup.html / popup.css / popup.js
├── processor.html / processor.js
├── lib/          (ocr, translate, overlay)
├── vendor/       (Tesseract.js)
├── tessdata/     (Japanese OCR model)
└── icons/
```
