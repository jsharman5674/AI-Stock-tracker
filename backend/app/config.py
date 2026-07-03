"""Application configuration.

All settings come from environment variables so the same code runs locally,
in CI, and in production without edits.
"""
import os


class Settings:
    # "sample" ships with realistic seeded data so the app runs with no
    # network access or API keys. Set DATA_PROVIDER=yfinance in production.
    DATA_PROVIDER: str = os.getenv("DATA_PROVIDER", "sample")

    # Claude API — required only for the AI analysis / chat endpoints.
    ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
    # Deep analysis (investment thesis, bull/bear, report explanation)
    ANALYSIS_MODEL: str = os.getenv("ANALYSIS_MODEL", "claude-opus-4-8")
    # High-volume, low-cost tasks (alert summaries, classification)
    FAST_MODEL: str = os.getenv("FAST_MODEL", "claude-haiku-4-5")

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./stocktracker.db")

    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:3000"
    ).split(",")


settings = Settings()
