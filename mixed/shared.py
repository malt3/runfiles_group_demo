"""Both Python entry points use the same code, wheel and data."""

import json
from pathlib import Path

from bottle import html_escape


def greeting():
    settings = json.loads(Path("resources/settings.json").read_text())
    translations = json.loads(Path("resources/greetings.json").read_text())
    return html_escape(translations[settings["locale"]])
