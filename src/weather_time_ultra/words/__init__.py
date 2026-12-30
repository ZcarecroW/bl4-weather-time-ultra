"""The words of the mod, in every language Borderlands 4 has. One file per language, all with the same keys; en.py is the original.

A better translation is welcome: change the text in the file of the language, leave the key and {0} as they are, and run the tests.
"""

from __future__ import annotations

from importlib import import_module

LANGUAGES = {
    "en": "English", "fr": "Français", "it": "Italiano", "de": "Deutsch", "es": "Español (España)", "es-419": "Español (Latinoamérica)",
    "pt-BR": "Português (Brasil)", "pl": "Polski", "ru": "Русский", "ja": "日本語 (Japanese)", "ko": "한국어 (Korean)",
    "zh-Hans": "简体中文 (Chinese)", "zh-Hant": "繁體中文 (Chinese)", "th": "ไทย (Thai)",
}


def tongue(culture: str) -> str:
    """The language for what the game calls its own: "de", "es-MX", "zh-Hant-TW"."""
    parts = culture.replace("_", "-").casefold().split("-")
    if parts[0] == "zh":
        return "zh-Hant" if {"hant", "tw", "hk", "mo"} & set(parts) else "zh-Hans"
    if parts[0] == "es":
        return "es" if len(parts) == 1 or parts[-1] == "es" else "es-419"
    if parts[0] == "pt":
        return "pt-BR"
    return parts[0] if parts[0] in LANGUAGES else "en"


def words_of(language: str) -> dict[str, str]:
    """Only the language in use is loaded."""
    return import_module(f".{language.casefold().replace('-', '_')}", __package__).WORDS


class Words:
    def __init__(self) -> None:
        self.language = ""
        self._words: dict[str, str] = {}
        self.speak("en")

    def speak(self, language: str) -> bool:
        """True when the language has changed."""
        if language == self.language:
            return False
        try:
            self._words = words_of(language)
        except (ImportError, SyntaxError, AttributeError):                    # a damaged file of a translator is no reason to fall silent
            self._words = words_of("en")
        self.language = language
        return True

    def __contains__(self, key: str) -> bool:
        return key in self._words

    def __call__(self, key: str, *values: object) -> str:
        text = self._words.get(key) or words_of("en")[key]
        return text.format(*values) if values else text
