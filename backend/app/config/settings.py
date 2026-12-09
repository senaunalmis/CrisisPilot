from dotenv import load_dotenv
import os

load_dotenv()


class Settings:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    mongodb_uri = os.getenv("MONGODB_URI")
    # A fixed, stable model, so that results can be reproduced. Google routes a
    # retired model to its replacement without an error, so check the
    # deprecations page before changing or keeping this.
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    # Minutes between automatic news checks. 0 turns them off.
    news_poll_minutes = int(os.getenv("NEWS_POLL_MINUTES", "15"))


settings = Settings()