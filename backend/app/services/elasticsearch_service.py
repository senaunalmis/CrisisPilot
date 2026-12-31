from elasticsearch import Elasticsearch

from app.config.settings import settings

es = Elasticsearch(settings.elasticsearch_url)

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


def search_events(query: str, size: int = 200) -> list[dict]:
    """The events with every word of the query. The last word may still be unfinished."""
    result = es.search(
        index=INDEX_NAME,
        query={
            "multi_match": {
                "query": query,
                "type": "bool_prefix",
                "operator": "and",
                "fields": ["event_text", "crisis_level"]
            }
        },
        size=size
    )
    return [hit["_source"] for hit in result["hits"]["hits"]]
