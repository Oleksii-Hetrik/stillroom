"""Speak structured data in source order. Keep a local reading for every table."""

import re
from collections import Counter


def phrase(label):
    # Preserve acronyms, mixed case names and units.
    return (
        label[:1].lower() + label[1:]
        if len(label) > 1 and not label[:2].isupper()
        else label
    )


def finish(sentence):
    return sentence if sentence.endswith((".", "!", "?")) else sentence + "."


def join(items):
    if len(items) < 3:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def style(headers):
    keys = [v.casefold() for v in headers]
    if len(keys) == 2:
        if keys[0] in {"setting", "settings", "option", "parameter", "preference"}:
            if keys[1] in {
                "your selection",
                "your choice",
                "selected value",
                "your setting",
            }:
                return "choices"
            if keys[1] in {"value", "selection", "setting"}:
                return "values"
        if keys[1] in {"definition", "meaning"}:
            return "definition"
        if keys[1] in {"purpose", "use", "primary use"}:
            return "purpose"
    if keys == ["session", "duration", "questions solved"]:
        return "sessions"
    if keys == ["model", "size", "device"]:
        return "models"
    return "general"


def tell(headers, record, index):
    name, *values = record
    kind = style(headers) if all(record) and len(record) == len(headers) else "general"
    if kind == "choices":
        if name.casefold() == "input":
            return f"You selected {values[0]} as your input"
        if name.casefold() in {"voice", "tone", "engine", "language", "theme"}:
            if name.casefold() == "voice":
                return f"You chose {values[0]} as your voice"
            if name.casefold() == "engine" and values[0] in {"VoiceDesign", "Kokoro"}:
                return f"{values[0]} is the speech engine you selected"
            return f"Your {name.lower()} is set to {values[0]}"
        if index % 2:
            return f"For {name}, you selected {values[0]}"
        return f"You set {name} to {values[0]}"
    if kind == "values":
        return f"{name} is set to {values[0]}"
    if kind == "definition":
        return f"{name} means {values[0]}"
    if kind == "purpose":
        return f"{name} is used for {values[0]}"
    if kind == "sessions":
        return f"The {phrase(name)} session lasted {values[0]}, with {values[1]} questions solved"
    if kind == "models":
        return f"{name} takes up {values[0]} and runs on the {values[1]}"

    if len(headers) == 1:
        return f"{headers[0] or 'The value'} is {name or 'unspecified'}"
    subject = name or f"the entry with no {phrase(headers[0]) or 'name'} given"
    if (
        headers[0].lower()
        not in {
            "",
            "name",
            "city",
            "country",
            "model",
            "item",
            "product",
            "term",
            "person",
            "student",
            "region",
            "category",
            "method",
            "option",
            "feature",
            "language",
            "planet",
            "year",
            "date",
            "month",
            "day",
            "session",
            "setting",
        }
        and name
    ):
        subject = f"{phrase(headers[0])} {name}"
    facts = []
    for label, value in zip(headers[1:], values):
        if not label:
            facts.append(f"an unlabeled value is {value or 'missing'}")
        elif not value:
            facts.append(f"no {phrase(label)} is given")
        elif label.lower().endswith("s") and not label.lower().endswith(
            ("ss", "us", "is", "ics")
        ):
            if re.fullmatch(r"\d+", value) and label.lower().endswith(
                (
                    "units",
                    "points",
                    "votes",
                    "moons",
                    "days",
                    "hours",
                    "minutes",
                    "items",
                    "questions",
                    "pages",
                )
            ):
                noun = phrase(label)
                facts.append(
                    f"there is one {noun[:-1]}"
                    if value == "1"
                    else f"there are {value} {noun}"
                )
            else:
                facts.append(f"the {phrase(label)} are {value}")
        else:
            facts.append(f"the {phrase(label)} is {value}")
    return f"For {subject}, {join(facts)}"


def reading(rows):
    if not rows:
        return ""
    if len(rows) == 1:
        return finish(", ".join(rows[0]))
    width = max(map(len, rows))
    if width * len(rows) > 100_000:
        raise ValueError("Choose a smaller table or check the separators.")
    headers, *entries = [r + [""] * (width - len(r)) for r in rows]
    return "\n".join(finish(tell(headers, r, i)) for i, r in enumerate(entries))


def prompt_data(rows):
    # Bound GPU work and keep sparse or irregular records on the exact local path.
    if not 2 <= len(rows) <= 9 or not 2 <= len(rows[0]) <= 6:
        return None
    if any(re.search(r"[()%°/\[\]$€£]|\bdegrees\b", h, re.IGNORECASE) for h in rows[0]):
        return None
    if style(rows[0]) != "general" or any(
        len(r) != len(rows[0]) or not all(r) for r in rows
    ):
        return None
    source = "\n".join(" | ".join(r) for r in rows)
    return source if len(source) <= 900 else None


def numbers(s):
    return Counter(
        re.findall(
            r"(?:(?:minus|plus|negative|positive)\s+|[+-])?\d+(?:[.,]\d+)*%?",
            s.casefold(),
        )
    )


def checked_reading(rows, answer):
    """Reject missing entries, reordered values, added numbers and obvious formatting."""
    lines = [s.strip() for s in answer.splitlines() if s.strip()]
    if len(lines) != len(rows) - 1:
        return None
    for line, record in zip(lines, rows[1:]):
        if re.search(r"\b(?:rows?|columns?)\b|[|*#]|^[-•]", line, re.IGNORECASE):
            return None
        if len(line) > 150 + sum(map(len, record)) or numbers(line) != numbers(
            " ".join(record)
        ):
            return None
        tail = line.casefold()
        for cell in record:
            found = re.search(r"(?<!\w)" + re.escape(cell.casefold()) + r"(?!\w)", tail)
            if not found:
                return None
            tail = tail[found.end() :]
    return "\n".join(lines)
