"""Check the question window with a stand-in for the user."""

import asyncio
from types import SimpleNamespace

import pytest

from fluid_loop.ask import ask

ENGLISH = [
    {"question": "Goal?", "options": ["farther", "slower"], "help": "What wins."},
    {"question": "Span in mm?", "options": ["171 mm (real seed)"]},
    {"question": "Mass in g?"},
]
KOREAN = [{"question": "날개폭은?", "options": ["171 mm", "160 mm"]}]


def run(typed, questions, action="accept", buttons=False):
    shown = {}

    async def elicit(message, schema, button_schema):
        shown.update((button_schema or schema)["properties"])
        content = {f"q{i:02d}": text for i, text in enumerate(typed, 1)}
        return SimpleNamespace(action=action, content=content)

    result = asyncio.run(ask(elicit, "Title", questions, "Not yet", buttons))
    return result, shown


def answers(typed, questions):
    return [item["answer"] for item in run(typed, questions)[0]["answers"]]


def test_letters_own_values_and_empty_fields():
    assert answers(["b", " 200 mm ", ""], ENGLISH) == ["slower", "200 mm", None]
    assert answers(["A.", "Not yet"], ENGLISH) == ["farther", None, None]


def test_a_number_is_always_a_value():
    assert answers(["2", "3", "1"], ENGLISH) == ["2", "3", "1"]


def test_korean_letters_and_the_same_keys_in_english_mode():
    assert answers(["ㄴ"], KOREAN) == ["160 mm"]
    assert answers(["s"], KOREAN) == ["160 mm"]
    assert answers(["200"], KOREAN) == ["200"]


def test_an_option_can_be_a_single_letter():
    questions = [{"question": "연결할까요?", "options": ["네", "나중에 하기"]}]
    assert answers(["네"], questions) == ["네"]
    assert answers(["ㄱ"], questions) == ["네"]


def test_a_letter_that_was_not_offered_is_reported():
    result, _ = run(["ㅂ"], KOREAN)
    assert result["answers"][0]["answer"] is None
    assert result["answers"][0]["how"].startswith("unclear")


def test_options_are_listed_with_the_question():
    _, shown = run([], ENGLISH)
    assert list(shown) == ["q01", "q02", "q03"]
    assert shown["q01"]["description"] == "What wins.\n  a. farther\n  b. slower"


def test_the_desktop_app_gets_buttons():
    result, shown = run(["slower", "200"], ENGLISH, buttons=True)
    assert [item["answer"] for item in result["answers"]] == ["slower", "200", None]
    assert [o["const"] for o in shown["q01"]["x-openai-suggestions"]] == ["farther", "slower"]
    assert shown["q01"]["description"] == "What wins."
    assert "x-openai-suggestions" not in shown["q03"]


def test_closing_the_window_answers_nothing():
    result, _ = run(["a"], ENGLISH, action="cancel")
    assert result == {"status": "closed without answering", "answers": []}


def test_refuses_bad_questions():
    repeated = [{"question": "Goal?", "options": ["same", "same"]}]
    for bad in ([], [{"question": " "}], repeated):
        with pytest.raises(ValueError):
            run([], bad)
