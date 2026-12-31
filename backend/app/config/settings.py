import os

from dotenv import load_dotenv

load_dotenv()


def _is_on(name: str, default: str) -> bool:
    return os.getenv(name, default).lower() == "true"


class Settings:
    """Read from the environment and from backend/.env. See backend/.env.example."""

    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    elasticsearch_url = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
    # The demo (scripts/demo.py) sets these two, so that it never touches real data.
    mongodb_database = os.getenv("MONGODB_DATABASE", "crisispilot")
    events_index = os.getenv("EVENTS_INDEX", "events")

    # "gemini" or "evren". Embeddings always come from Gemini.
    llm_provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    # A fixed model, so that results can be reproduced.
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    evren_api_key = os.getenv("EVREN_API_KEY")
    evren_base_url = os.getenv("EVREN_BASE_URL", "https://evren-llmapi.ssyz.org.tr/v1")
    evren_model = os.getenv("EVREN_MODEL", "gemma-4-31b")
    # Sent with every request, so that the switch on the EVREN key page cannot
    # change the results unnoticed.
    evren_thinking = _is_on("EVREN_THINKING", "true")

    # Minutes between automatic news checks. 0 turns them off.
    news_poll_minutes = int(os.getenv("NEWS_POLL_MINUTES", "15"))
    # Sends the session cookie only over https. Needed as soon as the system is not on localhost.
    secure_cookies = _is_on("SECURE_COOKIES", "false")
    api_docs = _is_on("API_DOCS", "false")

    @property
    def analysis_model(self) -> str:
        """The model that writes analyses, as it is recorded with each one."""
        if self.llm_provider == "gemini":
            return self.gemini_model
        return f"{self.evren_model} (thinking)" if self.evren_thinking else self.evren_model


settings = Settings()

if settings.llm_provider not in ("gemini", "evren"):
    raise ValueError("LLM_PROVIDER must be gemini or evren.")
if settings.llm_provider == "evren" and not settings.evren_api_key:
    raise ValueError("LLM_PROVIDER is evren, but EVREN_API_KEY is not set in backend/.env.")
