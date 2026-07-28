"""Translation backends: offline (Argos) and online (Deep Translator)."""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Common language codes for the UI
LANGUAGE_OPTIONS: Dict[str, str] = {
    "English": "en",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Italian": "it",
    "Portuguese": "pt",
    "Russian": "ru",
    "Chinese (Simplified)": "zh",
    "Japanese": "ja",
    "Korean": "ko",
    "Arabic": "ar",
    "Hindi": "hi",
    "Bengali": "bn",
    "Dutch": "nl",
    "Polish": "pl",
    "Turkish": "tr",
    "Vietnamese": "vi",
    "Thai": "th",
    "Indonesian": "id",
    "Ukrainian": "uk",
}


def code_to_label(code: str) -> str:
    for label, lang_code in LANGUAGE_OPTIONS.items():
        if lang_code == code:
            return label
    return code


class OfflineTranslator:
    """Fully local translation via Argos Translate."""

    def __init__(self):
        self._installed_pairs: set[Tuple[str, str]] = set()
        self._refresh_installed()

    def _refresh_installed(self) -> None:
        try:
            import argostranslate.translate

            self._installed_pairs.clear()
            for source in argostranslate.translate.get_installed_languages():
                for target in source.translations_from:
                    self._installed_pairs.add((source.code, target.code))
        except Exception as exc:
            logger.warning("Could not load Argos Translate: %s", exc)

    def is_available(self, source: str, target: str) -> bool:
        return (source, target) in self._installed_pairs

    def get_installed_pairs(self) -> List[Tuple[str, str]]:
        return sorted(self._installed_pairs)

    def install_language_pair(self, source: str, target: str) -> bool:
        """Download and install an Argos language package."""
        import argostranslate.package
        import argostranslate.translate

        argostranslate.package.update_package_index()
        available = argostranslate.package.get_available_packages()

        package = next(
            (p for p in available if p.from_code == source and p.to_code == target),
            None,
        )
        if package is None:
            logger.error("No Argos package for %s -> %s", source, target)
            return False

        download_path = package.download()
        argostranslate.package.install_from_path(download_path)
        self._refresh_installed()
        return True

    def translate(self, text: str, source: str, target: str) -> str:
        import argostranslate.translate

        if source == target:
            return text
        return argostranslate.translate.translate(text, source, target)


class OnlineTranslator:
    """Internet-based translation via Deep Translator (Google)."""

    def translate(self, text: str, source: str, target: str) -> str:
        from deep_translator import GoogleTranslator

        if source == target:
            return text
        src = source if source != "auto" else "auto"
        return GoogleTranslator(source=src, target=target).translate(text)


class Translator:
    """Unified translator with offline-first fallback to online."""

    def __init__(self, prefer_offline: bool = True):
        self.prefer_offline = prefer_offline
        self.offline = OfflineTranslator()
        self.online = OnlineTranslator()

    def translate(self, text: str, source: str, target: str) -> str:
        if not text.strip():
            return text

        if self.prefer_offline and self.offline.is_available(source, target):
            try:
                return self.offline.translate(text, source, target)
            except Exception as exc:
                logger.warning("Offline translation failed: %s", exc)

        try:
            return self.online.translate(text, source, target)
        except Exception as exc:
            logger.error("Online translation failed: %s", exc)
            return text

    def translate_batch(
        self, texts: List[str], source: str, target: str
    ) -> List[str]:
        return [self.translate(t, source, target) for t in texts]

    def ensure_offline_pair(self, source: str, target: str) -> bool:
        if self.offline.is_available(source, target):
            return True
        return self.offline.install_language_pair(source, target)
