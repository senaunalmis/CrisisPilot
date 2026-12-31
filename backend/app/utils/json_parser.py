import json


def parse_json_response(text: str):
    """Models sometimes put their JSON inside a Markdown code block."""
    return json.loads(text.replace("```json", "").replace("```", ""))
