"""Regression cases for tables embedded in longer copied responses."""

import pytest
from fastapi.testclient import TestClient

from app import app
from prepare import prepare

BEFORE = "You selected the following configuration."
AFTER = "When you pressed Play, those sentences went to VoiceDesign."
SETTINGS = "Setting\tYour selection\nInput\tPasted table\nRead as\tExplain content\nVoice\tVelvet\nTone\tFocused\nEngine\tVoiceDesign"
EXPECTED = [
    "You selected Pasted table as your input.",
    "For Read as, you selected Explain content.",
    "You chose Velvet as your voice.",
    "Your tone is set to Focused.",
    "VoiceDesign is the speech engine you selected.",
]


@pytest.mark.parametrize(
    "mode,sep",
    [
        ("auto", "\t"),
        ("mixed", "\t"),
        ("mixed", "    "),
        ("mixed", " | "),
        ("mixed", ","),
        ("mixed", ";"),
    ],
)
def test_screenshot(mode, sep, monkeypatch):
    monkeypatch.setattr("prepare.gpu", lambda _: pytest.fail("unnecessary GPU call"))
    clip = "\n".join([BEFORE, SETTINGS.replace("\t", sep), AFTER])
    response = TestClient(app).post(
        "/prepare", data={"mode": mode, "text": clip.replace("\n", "\r\n")}
    )
    assert response.json() == {"lines": [BEFORE, *EXPECTED, AFTER], "generated": False}


def test_mixed_document(monkeypatch):
    def explain(job):
        assert len(job["items"]) == 1
        if job["items"][0]["kind"] == "table":
            return ["Invalid reading."]
        assert "Name\tScore" in job["items"][0]["text"]
        return ["Explained code."]

    monkeypatch.setattr("prepare.gpu", explain)
    fence = chr(96) * 3
    source = "\n".join(
        [
            BEFORE,
            SETTINGS,
            "Next section.",
            fence + "python",
            "Name\tScore",
            "Ada\t9",
            fence,
            "Results.",
            "Name,Score",
            '"Lee, Ada",8',
            "Ben,0",
            AFTER,
        ]
    )
    result = prepare(filename="copied.txt", raw=source.encode(), mode="mixed")
    assert result["lines"] == [
        BEFORE,
        *EXPECTED,
        "Next section.",
        "Explained code.",
        "Results.",
        "For Lee, Ada, the score is 8.",
        "For Ben, the score is 0.",
        AFTER,
    ]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr("prepare.gpu", lambda _: [])


@pytest.mark.parametrize("mode", ["auto", "mixed"])
def test_markdown_boundaries(mode):
    source = (
        "Before.\n| Name | Score |\n| --- | --- |\n| Ada | 7 |\nAfter.\n" + SETTINGS
    )
    assert prepare(source, mode)["lines"] == [
        "Before.",
        "For Ada, the score is 7.",
        "After.",
        *EXPECTED,
    ]


def test_deliberate_ambiguity():
    source = "First, read carefully.\nSecond, check the result.\nFinally, review it."
    assert prepare(source, "mixed")["lines"] == source.splitlines()
    assert prepare("A B\none two\nthree four", "mixed")["lines"] == [
        "A B",
        "one two",
        "three four",
    ]
    assert prepare(SETTINGS, "script")["lines"][0] == "Setting Your selection"
    assert prepare(SETTINGS, "table")["lines"] == EXPECTED


def test_empty_cells_and_html():
    assert prepare("Intro.\nName\tCount\tUnit\nA\t\tkg\nB\t0\t\nDone.", "mixed")[
        "lines"
    ] == [
        "Intro.",
        "For A, no count is given and the unit is kg.",
        "For B, the count is 0 and no unit is given.",
        "Done.",
    ]
    assert prepare(
        "Intro.\n<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>\nDone.",
        "mixed",
    )["lines"] == ["Intro.", "For A 1, the B is 2.", "Done."]
