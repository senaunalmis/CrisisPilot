from dotenv import load_dotenv
import os

load_dotenv()


class Settings:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    mongodb_uri = os.getenv("MONGODB_URI")
    # The demo (scripts/demo.py) sets these two, so that it never touches real data.
    mongodb_database = os.getenv("MONGODB_DATABASE", "crisispilot")
    events_index = os.getenv("EVENTS_INDEX", "events")
    # A fixed, stable model, so that results can be reproduced. Google routes a
    # retired model to its replacement without an error, so check the
    # deprecations page before changing or keeping this.
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    # "gemini" or "evren". Embeddings always come from Gemini.
    llm_provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    # EVREN, the platform of the Presidency of Defence Industries. Its API is
    # OpenAI-compatible. Name a model: "auto" lets the platform choose, and
    # results could then not be reproduced.
    evren_api_key = os.getenv("EVREN_API_KEY")
    evren_base_url = os.getenv("EVREN_BASE_URL", "https://evren-llmapi.ssyz.org.tr/v1")
    evren_model = os.getenv("EVREN_MODEL", "gemma-4-31b")
    # Sent with every request, so that the switch on the EVREN key page cannot
    # change the results unnoticed.
    evren_thinking = os.getenv("EVREN_THINKING", "true").lower() == "true"

    @property
    def analysis_model(self) -> str:
        """The model that writes analyses, as it is recorded with each one."""
        if self.llm_provider == "gemini":
            return self.gemini_model
        return f"{self.evren_model} (thinking)" if self.evren_thinking else self.evren_model
    # Sends the session cookie only over https. Turn it on when the system is not used on localhost.
    secure_cookies = os.getenv("SECURE_COOKIES", "false").lower() == "true"
    # Minutes between automatic news checks. 0 turns them off.
    news_poll_minutes = int(os.getenv("NEWS_POLL_MINUTES", "15"))


if Settings.llm_provider not in ("gemini", "evren"):
    raise ValueError("LLM_PROVIDER must be gemini or evren.")
if Settings.llm_provider == "evren" and not Settings.evren_api_key:
    raise ValueError("LLM_PROVIDER is evren, but EVREN_API_KEY is not set in backend/.env.")

settings = Settings()