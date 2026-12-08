import logging
import os
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.models.signal import SignalTriage
from app.services import news_service, signal_service
from app.services.gemini_service import AnalysisError

NOW = datetime.now(timezone.utc)


def item(title="Port closed", link="https://example.com/a", age=timedelta(hours=1), extra=""):
    return (
        f"<item><title>{title}</title><link>{link}</link>"
        f"<description>&lt;p&gt;Fire &amp;amp; smoke&lt;/p&gt;</description>"
        f"<pubDate>{format_datetime(NOW - age)}</pubDate>{extra}</item>"
    )


def feed(*items) -> bytes:
    return (
        '<rss version="2.0" xmlns:gdacs="http://www.gdacs.org"><channel>'
        f"{''.join(items)}</channel></rss>"
    ).encode()


def signal(number, **changes) -> dict:
    return {
        "_id": f"id{number}", "source": "gCaptain", "title": f"News {number}",
        "summary": "Text", "link": "https://example.com", "published_at": NOW,
        "relevant": None, "event_id": None,
    } | changes


class ParseFeedTest(unittest.TestCase):
    def test_reads_item_as_plain_text(self):
        [news] = news_service.parse_feed("gCaptain", feed(item()))
        self.assertEqual(news["title"], "Port closed")
        self.assertEqual(news["summary"], "Fire & smoke")
        self.assertIsNone(news["relevant"])

    def test_same_link_has_same_id(self):
        first, second = news_service.parse_feed("x", feed(item(), item(title="Updated")))
        self.assertEqual(first["_id"], second["_id"])

    def test_skips_unusable_items(self):
        green = "<gdacs:alertlevel>Green</gdacs:alertlevel>"
        content = feed(
            item(age=timedelta(days=10)), item(link="javascript:alert(1)"), item(extra=green)
        )
        self.assertEqual(news_service.parse_feed("x", content), [])

    def test_rejects_a_page_that_is_not_a_feed(self):
        with self.assertRaises(ValueError):
            news_service.parse_feed("x", b"<html><body>Blocked<br></body>")


class FetchNewsTest(unittest.TestCase):
    def test_one_failed_feed_does_not_stop_the_others(self):
        def respond(request):
            if "bbc" in request.url.host:
                return httpx.Response(500)
            return httpx.Response(200, content=feed(item()))

        http = httpx.Client(transport=httpx.MockTransport(respond))
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        with patch.object(news_service.httpx, "Client", return_value=http):
            items, failed = news_service.fetch_news()
        self.assertEqual(failed, ["BBC World"])
        self.assertEqual(len(items), len(news_service.NEWS_FEEDS) - 1)


class SignalServiceTest(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(signal_service, "SignalRepository")
        self.repository = patcher.start()
        self.addCleanup(patcher.stop)

    def test_triage_marks_selected_and_other_items(self):
        self.repository.get_unassessed.return_value = [signal(1), signal(2), signal(3)]
        output = SignalTriage(disruptions=[2, 99])
        with patch.object(signal_service, "generate_validated", return_value=output):
            signal_service.triage_signals()
        calls = [call.args for call in self.repository.set_relevance.call_args_list]
        self.assertEqual(calls, [(["id2"], True), (["id1", "id3"], False)])

    def test_failed_filter_is_reported_and_marks_nothing(self):
        self.repository.get_unassessed.return_value = [signal(1)]
        self.repository.get_open.return_value = []
        with (
            patch.object(signal_service, "fetch_news", return_value=([], ["GDACS"])),
            patch.object(signal_service, "generate_validated", side_effect=AnalysisError),
        ):
            result = signal_service.refresh_signals()
        self.assertTrue(result["filterFailed"])
        self.assertEqual(result["failedSources"], ["GDACS"])
        self.repository.set_relevance.assert_not_called()

    def test_analysis_keeps_the_source(self):
        self.repository.get_by_id.return_value = signal(1)
        with patch.object(signal_service, "analyze_and_store", return_value={"_id": "e1"}) as run:
            self.assertEqual(signal_service.analyze_signal("id1"), "e1")
        self.assertEqual(run.call_args.kwargs["source_url"], "https://example.com")
        self.repository.set_event.assert_called_once_with("id1", "e1")

    def test_analyzed_signal_is_not_analyzed_again(self):
        self.repository.get_by_id.return_value = signal(1, event_id="e1")
        with patch.object(signal_service, "analyze_and_store") as run:
            self.assertEqual(signal_service.analyze_signal("id1"), "e1")
        run.assert_not_called()

    def test_endpoint_errors(self):
        api = TestClient(app)
        self.repository.get_by_id.return_value = None
        self.assertEqual(api.post("/api/signals/x/analyze").status_code, 404)
        self.repository.get_by_id.return_value = signal(1)
        with patch.object(signal_service, "analyze_and_store", side_effect=AnalysisError("busy")):
            response = api.post("/api/signals/id1/analyze")
        self.assertEqual((response.status_code, response.json()), (502, {"detail": "busy"}))
        self.repository.set_event.assert_not_called()


if __name__ == "__main__":
    unittest.main()
