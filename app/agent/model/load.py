import os
from pathlib import Path
from strands.models.gemini import GeminiModel


def _load_dotenv_if_present() -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding existing env vars."""
    for candidate in (
        Path(__file__).resolve().parents[1] / ".env",
        Path(__file__).resolve().parents[3] / ".env",
    ):
        if candidate.is_file():
            for raw_line in candidate.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value


def load_model() -> GeminiModel:
    """Get Google Gemini model client via the Gemini Developer API (Google AI Studio)."""
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add GEMINI_API_KEY=your_key to your .env file "
            "or set $env:GEMINI_API_KEY in PowerShell."
        )

    return GeminiModel(
        client_args={
            "api_key": api_key,
            "vertexai": False,
        },
        model_id="gemini-3.5-flash-lite",
        params={
            "temperature": 0.7,
            "max_output_tokens": 1024,
        },
    )

