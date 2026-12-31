from pymongo import MongoClient

from app.config.settings import settings

# tz_aware: without it, stored UTC times reach the browser as local times.
client = MongoClient(settings.mongodb_uri, tz_aware=True)

db = client[settings.mongodb_database]
