import os
from pathlib import Path
from strands.models.gemini import GeminiModel


def _read_env_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def _load_dotenv_if_present() -> None:
    """Load KEY=VALUE pairs from local env files without overriding existing env vars."""
    here = Path(__file__).resolve()
    agent_dir = here.parents[1]
    project_root = here.parents[3]
    for candidate in (
        agent_dir / ".env",
        agent_dir / ".env.local",
        project_root / ".env",
        project_root / ".env.local",
        project_root / "agentcore" / ".env.local",
    ):
        if candidate.is_file():
            for raw_line in _read_env_text(candidate).splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                value = "".join(ch for ch in value if ord(ch) >= 32 and ord(ch) != 127)
                if key and value and key not in os.environ:
                    os.environ[key] = value


def load_model() -> GeminiModel:
    """Get Gemini model client via the Gemini Developer API (Google AI Studio)."""
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add GEMINI_API_KEY=your_key to agentcore/.env.local "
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