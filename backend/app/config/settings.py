from dotenv import load_dotenv
import os

load_dotenv()


class Settings:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    mongodb_uri = os.getenv("MONGODB_URI")
    # Minutes between automatic news checks. 0 turns them off.
    news_poll_minutes = int(os.getenv("NEWS_POLL_MINUTES", "15"))


settings = Settings()