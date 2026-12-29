"""Ask the user several questions in one window inside Codex.

The desktop app shows the options as buttons with a field for the user's own
value below them. The terminal cannot do that: there every question has one text
field with its options listed above it, and the user types the letter of an
option or their own value. Options have letters, not numbers, because "3" could
mean the third option or the value 3. An empty field means not decided, and all
answers are sent together.
"""

import re

MAX_QUESTIONS = 12
KOREAN = "ㄱㄴㄷㄹㅁㅂㅅㅇ"
KOREAN_KEYS = "rsefaqtd"  # The same keys while the keyboard is set to English.
ENGLISH = "abcdefgh"


async def ask(elicit, title, questions, undecided, buttons=False):
    """Show the window and return all answers.

    elicit(message, schema, button_schema) returns the client's answer. Set
    buttons if the client can show options as buttons.
    """
    _check(questions)
    text = " ".join([title, *(item["question"] for item in questions)])
    korean = bool(re.search("[가-힣]", text))
    letters = KOREAN if korean else ENGLISH
    # Codex shows the fields in alphabetical order, so the names carry the order.
    names = [f"q{number:02d}" for number in range(1, len(questions) + 1)]
    fields, button_fields = {}, {}
    for number, (name, item) in enumerate(zip(names, questions), 1):
        lines = [item["help"]] if item.get("help") else []
        lines += [f"  {a}. {option}" for a, option in zip(letters, item.get("options", []))]
        fields[name] = {
            "type": "string",
            "title": f"({number}/{len(questions)}) {item['question']}",
            "description": "\n".join(lines),
        }
        button_fields[name] = {"type": "string", "title": item["question"]}
        if item.get("help"):
            button_fields[name]["description"] = item["help"]
        if item.get("options"):
            button_fields[name]["x-openai-suggestions"] = [
                {"const": option, "title": option} for option in item["options"]
            ]
    reply = await elicit(title, _form(fields), _form(button_fields) if buttons else None)
    if reply.action != "accept":
        return {"status": "closed without answering", "answers": []}

    content = reply.content or {}
    answers = []
    for name, item in zip(names, questions):
        typed = str(content.get(name) or "").strip()
        answer, how = _read(typed, item.get("options", []), undecided, korean)
        answers.append({"question": item["question"], "answer": answer, "how": how})
    return {"status": "answered", "answers": answers}


def _form(fields):
    return {"type": "object", "properties": fields, "required": []}


def _read(typed, options, undecided, korean):
    """Return the answer and how it was given."""
    if not typed or typed == undecided:
        return None, "not decided"
    if typed in options:  # Before the letters: an option can be one letter, such as "네".
        return typed, "chosen from the options"
    letter = typed.rstrip(".) ").lower()
    if len(letter) == 1 and letter.isalpha():
        keys = [KOREAN, KOREAN_KEYS] if korean else [ENGLISH]
        for row in keys:
            if letter in row[: len(options)]:
                return options[row.index(letter)], "chosen from the options"
        return None, f"unclear: the user typed {typed!r}, which is not one of the letters"
    return typed, "typed by the user"


def _check(questions):
    if not 1 <= len(questions) <= MAX_QUESTIONS:
        raise ValueError(f"Ask between 1 and {MAX_QUESTIONS} questions.")
    for item in questions:
        if not str(item.get("question", "")).strip():
            raise ValueError("Every question needs a text in 'question'.")
        options = item.get("options", [])
        if not all(isinstance(option, str) and option.strip() for option in options):
            raise ValueError("Options must be texts that are not empty.")
        if len(options) > len(ENGLISH) or len(set(options)) != len(options):
            raise ValueError(
                f"Give at most {len(ENGLISH)} different options: {item['question']}"
            )
