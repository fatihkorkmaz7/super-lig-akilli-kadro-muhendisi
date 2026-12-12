from dataclasses import dataclass, field
from os import environ
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values


@dataclass(frozen=True)
class EvrenSettings:
    key: str = field(repr=False)
    base_url: str
    models: tuple[str, ...]
    max_tokens: int

    @classmethod
    def load(cls) -> "EvrenSettings | None":
        values = dotenv_values(Path(__file__).resolve().parent.parent / ".env", interpolate=False)

        def setting(name: str, default: str = "") -> str:
            return (environ.get(name) or values.get(name) or default).strip()

        key = setting("EVREN_API_KEY")
        if not key:
            return None
        url = setting("EVREN_BASE_URL", "https://evren-llmapi.ssyz.org.tr/v1").rstrip("/")
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != "evren-llmapi.ssyz.org.tr" or
                parsed.path != "/v1" or parsed.query or parsed.fragment):
            raise ValueError("EVREN_BASE_URL, Evren’in HTTPS API adresi olmalı.")
        models = tuple(dict.fromkeys(name.strip() for name in setting("EVREN_MODEL_CHAIN", "auto").split(",")
                                     if name.strip()))
        max_tokens = int(setting("EVREN_MAX_TOKENS", "4096"))
        if max_tokens < 1 or not models:
            raise ValueError("Evren model sırası veya çıktı sınırı geçersiz.")
        return cls(key, url, models, max_tokens)
