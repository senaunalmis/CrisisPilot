from elasticsearch import Elasticsearch

from app.config.settings import settings

es = Elasticsearch("http://localhost:9200")


INDEX_NAME = settings.events_index


def create_index():
    if not es.indices.exists(index=INDEX_NAME):
        es.indices.create(
            index=INDEX_NAME,
            mappings={
                "properties": {
                    "event_text": {"type": "text"},
                    "risk_score": {"type": "float"},
                    "crisis_level": {"type": "keyword"},
                    "created_at": {"type": "date"}
                }
            }
        )


def index_event(event: dict):
    return es.index(index=INDEX_NAME, document=event)


def search_events(query: str, size: int = 10) -> list[dict]:
    result = es.search(
        index=INDEX_NAME,
        query={
            "multi_match": {
                "query": query,
                "fields": ["event_text", "crisis_level"]
            }
        },
        size=size
    )
    return [hit["_source"] for hit in result["hits"]["hits"]]
