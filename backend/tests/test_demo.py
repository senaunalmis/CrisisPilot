"""The demo must never open or empty the real database. No service is needed."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def run(code: str) -> subprocess.CompletedProcess:
    """In a process of its own, because the demo changes the settings of the app."""
    env = {
        **os.environ,
        "GEMINI_API_KEY": "test-key",
        "MONGODB_URI": "mongodb://127.0.0.1:1",
        "MONGODB_DATABASE": "crisispilot",
    }
    return subprocess.run(
        [sys.executable, "-W", "ignore", "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True
    )


class DemoTest(unittest.TestCase):
    def test_uses_its_own_database_and_index(self):
        result = run(
            "from scripts import demo\n"
            "from app.services.elasticsearch_service import INDEX_NAME\n"
            "from app.config.settings import settings\n"
            "print(demo.db.name, INDEX_NAME, settings.news_poll_minutes)"
        )
        self.assertEqual(result.stdout.split(), ["crisispilot_demo", "crisispilot_demo", "0"], result.stderr)

    def test_refuses_to_empty_another_database(self):
        result = run(
            "from unittest.mock import Mock\n"
            "from scripts import demo\n"
            "demo.db, demo.client = demo.client['crisispilot'], Mock()\n"
            "try:\n"
            "    demo.fill_database(demo.utc_now())\n"
            "except SystemExit as error:\n"
            "    print(error, demo.client.drop_database.called)"
        )
        self.assertIn("refuses to empty the database crisispilot. False", result.stdout, result.stderr)

    def test_stops_before_emptying_anything_when_the_port_is_in_use(self):
        result = run(
            "import socket\n"
            "from unittest.mock import Mock\n"
            "from scripts import demo\n"
            "server = socket.create_server(('127.0.0.1', 0))\n"
            "demo.PORT = server.getsockname()[1]\n"
            "demo.fill_database, demo.uvicorn = Mock(), Mock()\n"
            "try:\n"
            "    demo.main()\n"
            "except SystemExit as error:\n"
            "    print(error)\n"
            "print(demo.fill_database.called, demo.uvicorn.run.called)"
        )
        self.assertIn("is in use", result.stdout, result.stderr)
        self.assertNotIn("Real data is not touched", result.stdout)
        self.assertEqual(result.stdout.splitlines()[-1], "False False")

    def test_example_events_can_be_searched(self):
        result = run(
            "from unittest.mock import Mock\n"
            "from scripts import demo\n"
            "events = demo.build_events(demo.utc_now())\n"
            "demo.db, demo.es, demo.create_index, demo.index_event = Mock(), Mock(), Mock(), Mock()\n"
            "demo.db.events.find.return_value = events\n"
            "demo.fill_index()\n"
            "print(demo.es.indices.delete.call_args.kwargs['index'])\n"
            "texts = [call.args[0]['event_text'] for call in demo.index_event.call_args_list]\n"
            "print(texts == [event['event_text'] for event in events])"
        )
        self.assertEqual(result.stdout.split(), ["crisispilot_demo", "True"], result.stderr)

    def test_events_show_every_kind_of_claim(self):
        result = run(
            "from scripts import demo\n"
            "for event in demo.build_events(demo.utc_now()):\n"
            "    grounding = event['response']['grounding']\n"
            "    print(event['title'][:5], grounding['supported'], grounding['assumption'], grounding['invalid'])"
        )
        self.assertEqual(result.stdout.splitlines(), ["DEMO: 2 1 1"] * 4, result.stderr)

    def test_normal_start_uses_the_real_database(self):
        code = "import os; del os.environ['MONGODB_DATABASE']\nfrom app.database.mongodb import db\nprint(db.name)"
        self.assertEqual(run(code).stdout.split(), ["crisispilot"])


if __name__ == "__main__":
    unittest.main()
