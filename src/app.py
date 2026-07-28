"""Desktop GUI for local OCR translation with text overlay."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable, List, Optional

import customtkinter as ctk
import cv2
import numpy as np
from PIL import Image, ImageTk

from .ocr_engine import OCREngine, TextRegion
from .overlay_renderer import render_overlay
from .translator import LANGUAGE_OPTIONS, Translator, code_to_label


class OCRTranslateApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self.title("Local OCR Translator")
        self.geometry("1200x800")
        self.minsize(900, 600)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._source_image: Optional[np.ndarray] = None
        self._result_image: Optional[np.ndarray] = None
        self._regions: List[TextRegion] = []
        self._translations: List[str] = []
        self._image_path: Optional[str] = None
        self._photo_original: Optional[ImageTk.PhotoImage] = None
        self._photo_result: Optional[ImageTk.PhotoImage] = None
        self._processing = False

        self._ocr_engine: Optional[OCREngine] = None
        self._translator = Translator(prefer_offline=True)

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- Top toolbar ---
        toolbar = ctk.CTkFrame(self)
        toolbar.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        toolbar.grid_columnconfigure(8, weight=1)

        ctk.CTkButton(toolbar, text="Open Image", width=120, command=self._open_image).grid(
            row=0, column=0, padx=(8, 4), pady=8
        )

        ctk.CTkLabel(toolbar, text="OCR Language:").grid(row=0, column=1, padx=(12, 4))
        self.ocr_lang_var = ctk.StringVar(value="English")
        self.ocr_lang_menu = ctk.CTkOptionMenu(
            toolbar,
            variable=self.ocr_lang_var,
            values=list(LANGUAGE_OPTIONS.keys()),
            width=160,
        )
        self.ocr_lang_menu.grid(row=0, column=2, padx=4)

        ctk.CTkLabel(toolbar, text="Translate to:").grid(row=0, column=3, padx=(12, 4))
        self.target_lang_var = ctk.StringVar(value="Spanish")
        self.target_lang_menu = ctk.CTkOptionMenu(
            toolbar,
            variable=self.target_lang_var,
            values=list(LANGUAGE_OPTIONS.keys()),
            width=160,
        )
        self.target_lang_menu.grid(row=0, column=4, padx=4)

        self.offline_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            toolbar,
            text="Prefer offline translation",
            variable=self.offline_var,
        ).grid(row=0, column=5, padx=(12, 4))

        self.translate_btn = ctk.CTkButton(
            toolbar,
            text="Translate & Overlay",
            width=160,
            command=self._start_translation,
            fg_color="#2ecc71",
            hover_color="#27ae60",
        )
        self.translate_btn.grid(row=0, column=6, padx=(12, 4))

        ctk.CTkButton(toolbar, text="Save Result", width=120, command=self._save_result).grid(
            row=0, column=7, padx=4
        )

        # --- Image panels ---
        panels = ctk.CTkFrame(self)
        panels.grid(row=1, column=0, sticky="nsew", padx=12, pady=6)
        panels.grid_columnconfigure(0, weight=1)
        panels.grid_columnconfigure(1, weight=1)
        panels.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(panels, text="Original", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=0, column=0, pady=(8, 4)
        )
        ctk.CTkLabel(panels, text="Translated Overlay", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=0, column=1, pady=(8, 4)
        )

        self.original_canvas = tk.Canvas(panels, bg="#1a1a1a", highlightthickness=0)
        self.original_canvas.grid(row=1, column=0, sticky="nsew", padx=(8, 4), pady=(0, 8))

        self.result_canvas = tk.Canvas(panels, bg="#1a1a1a", highlightthickness=0)
        self.result_canvas.grid(row=1, column=1, sticky="nsew", padx=(4, 8), pady=(0, 8))

        # --- Bottom: status + text log ---
        bottom = ctk.CTkFrame(self)
        bottom.grid(row=2, column=0, sticky="ew", padx=12, pady=(6, 12))
        bottom.grid_columnconfigure(0, weight=1)

        self.status_var = ctk.StringVar(value="Open an image to get started.")
        ctk.CTkLabel(bottom, textvariable=self.status_var, anchor="w").grid(
            row=0, column=0, sticky="ew", padx=12, pady=(8, 4)
        )

        self.text_log = ctk.CTkTextbox(bottom, height=120)
        self.text_log.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.text_log.configure(state="disabled")

        self.bind("<Configure>", self._on_resize)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        self.update_idletasks()

    def _log(self, message: str) -> None:
        self.text_log.configure(state="normal")
        self.text_log.insert("end", message + "\n")
        self.text_log.see("end")
        self.text_log.configure(state="disabled")

    def _clear_log(self) -> None:
        self.text_log.configure(state="normal")
        self.text_log.delete("1.0", "end")
        self.text_log.configure(state="disabled")

    def _open_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Select an image",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.webp *.tiff"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return

        image = cv2.imread(path)
        if image is None:
            messagebox.showerror("Error", f"Could not load image:\n{path}")
            return

        self._image_path = path
        self._source_image = image
        self._result_image = None
        self._regions = []
        self._translations = []
        self._clear_log()
        self._display_image(self.original_canvas, image, "_photo_original")
        self.result_canvas.delete("all")
        self._set_status(f"Loaded: {os.path.basename(path)}")

    def _display_image(
        self, canvas: tk.Canvas, image: np.ndarray, photo_attr: str
    ) -> None:
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)

        canvas_w = max(canvas.winfo_width(), 400)
        canvas_h = max(canvas.winfo_height(), 300)
        pil.thumbnail((canvas_w - 8, canvas_h - 8), Image.Resampling.LANCZOS)

        photo = ImageTk.PhotoImage(pil)
        setattr(self, photo_attr, photo)

        canvas.delete("all")
        canvas.create_image(canvas_w // 2, canvas_h // 2, image=photo, anchor="center")

    def _on_resize(self, _event=None) -> None:
        if self._source_image is not None:
            self._display_image(self.original_canvas, self._source_image, "_photo_original")
        if self._result_image is not None:
            self._display_image(self.result_canvas, self._result_image, "_photo_result")

    def _get_ocr_lang_code(self) -> str:
        return LANGUAGE_OPTIONS[self.ocr_lang_var.get()]

    def _get_target_lang_code(self) -> str:
        return LANGUAGE_OPTIONS[self.target_lang_var.get()]

    def _start_translation(self) -> None:
        if self._source_image is None:
            messagebox.showwarning("No image", "Please open an image first.")
            return
        if self._processing:
            return

        self._processing = True
        self.translate_btn.configure(state="disabled")
        self._clear_log()
        self._set_status("Processing... (first run may download OCR models)")

        thread = threading.Thread(target=self._run_pipeline, daemon=True)
        thread.start()

    def _run_pipeline(self) -> None:
        try:
            ocr_code = self._get_ocr_lang_code()
            target_code = self._get_target_lang_code()
            self._translator.prefer_offline = self.offline_var.get()

            self._safe_ui(self._set_status, f"Running OCR ({code_to_label(ocr_code)})...")
            engine = OCREngine(languages=[ocr_code])
            regions = engine.detect(self._source_image)

            if not regions:
                self._safe_ui(
                    messagebox.showinfo,
                    "No text found",
                    "No text was detected in this image. Try a different OCR language.",
                )
                return

            self._safe_ui(self._log, f"Found {len(regions)} text region(s):")
            for i, r in enumerate(regions, 1):
                self._safe_ui(self._log, f"  {i}. [{r.confidence:.0%}] {r.text}")

            source_code = ocr_code
            if self._translator.prefer_offline:
                self._safe_ui(
                    self._set_status,
                    f"Ensuring offline translation {code_to_label(source_code)} → {code_to_label(target_code)}...",
                )
                installed = self._translator.ensure_offline_pair(source_code, target_code)
                if not installed:
                    self._safe_ui(
                        self._log,
                        "Offline pair not available — falling back to online translation.",
                    )

            self._safe_ui(
                self._set_status,
                f"Translating to {code_to_label(target_code)}...",
            )
            texts = [r.text for r in regions]
            translations = self._translator.translate_batch(texts, source_code, target_code)

            self._safe_ui(self._log, "\nTranslations:")
            for orig, trans in zip(texts, translations):
                self._safe_ui(self._log, f"  {orig}  →  {trans}")

            self._safe_ui(self._set_status, "Rendering overlay...")
            result = render_overlay(self._source_image, regions, translations)

            self._regions = regions
            self._translations = translations
            self._result_image = result

            self._safe_ui(self._display_image, self.result_canvas, result, "_photo_result")
            self._safe_ui(self._set_status, "Done! Translated text overlaid on image.")

        except Exception as exc:
            self._safe_ui(messagebox.showerror, "Error", str(exc))
            self._safe_ui(self._set_status, f"Error: {exc}")
        finally:
            self._processing = False
            self._safe_ui(self.translate_btn.configure, state="normal")

    def _safe_ui(self, func: Callable, *args, **kwargs) -> None:
        self.after(0, lambda: func(*args, **kwargs))

    def _save_result(self) -> None:
        if self._result_image is None:
            messagebox.showwarning("Nothing to save", "Run translation first.")
            return

        default_name = "translated.png"
        if self._image_path:
            base, _ = os.path.splitext(os.path.basename(self._image_path))
            default_name = f"{base}_translated.png"

        path = filedialog.asksaveasfilename(
            title="Save translated image",
            defaultextension=".png",
            initialfile=default_name,
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("All files", "*.*")],
        )
        if path:
            cv2.imwrite(path, self._result_image)
            self._set_status(f"Saved: {path}")


def run_app() -> None:
    app = OCRTranslateApp()
    app.mainloop()
