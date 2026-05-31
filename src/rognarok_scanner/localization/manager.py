"""JSON based localization manager used by CLI, GUI and errors."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

DEFAULT_LANG = "en"
SUPPORTED_LANGS = {"en", "ru"}


class LocalizationManager:
    """Загружает локализованные строки из JSON-файлов пакета."""

    def __init__(self, lang: str = DEFAULT_LANG) -> None:
        self.lang = self.normalize_lang(lang)
        self._fallback = self._load(DEFAULT_LANG)
        self._messages = self._load(self.lang)

    @staticmethod
    def normalize_lang(lang: str | None) -> str:
        if not lang:
            return DEFAULT_LANG
        normalized = lang.lower().replace("-", "_").split("_")[0]
        return normalized if normalized in SUPPORTED_LANGS else DEFAULT_LANG

    def set_language(self, lang: str) -> None:
        self.lang = self.normalize_lang(lang)
        self._messages = self._load(self.lang)

    def t(self, key: str, **kwargs: Any) -> str:
        template = self._messages.get(key, self._fallback.get(key, key))
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template

    def _load(self, lang: str) -> dict[str, str]:
        file_name = f"{lang}.json"
        try:
            with resources.files("rognarok_scanner.locales").joinpath(file_name).open(
                "r",
                encoding="utf-8",
            ) as file:
                return json.load(file)
        except (FileNotFoundError, ModuleNotFoundError):
            local_path = Path(__file__).resolve().parents[1] / "locales" / file_name
            with local_path.open("r", encoding="utf-8") as file:
                return json.load(file)

