"""Natural readings, including validation of optional language model output."""

import pytest

from narration import prompt_data
from prepare import prepare

CLIP = "Intro.\nName\tScore\nAda\t9\nSam\t7\nDone."
VALID = "Ada scored 9.\nSam scored 7."


def test_rewrite_only_the_table(monkeypatch):
    def rewrite(job):
        assert job["items"] == [
            {"kind": "table", "text": "Name | Score\nAda | 9\nSam | 7"}
        ]
        return [VALID]

    monkeypatch.setattr("prepare.gpu", rewrite)
    assert prepare(CLIP, "mixed") == {
        "lines": ["Intro.", "Ada scored 9.", "Sam scored 7.", "Done."],
        "generated": True,
    }


@pytest.mark.parametrize(
    "answer",
    [
        "Ada scored 9.",
        "Ada scored 7.\nSam scored 9.",
        "Ada scored 9 out of 10.\nSam scored 7.",
        "Row one, Ada scored 9.\nSam scored 7.",
        "Ada scored 9.\nSam scored 70.",
        "Score 9 for Ada.\nSam scored 7.",
        "Ada scored minus 9.\nSam scored 7.",
        None,
    ],
)
def test_bad_interpretations_and_unavailable_gpu(monkeypatch, answer):
    def rewrite(job):
        if answer is None:
            raise RuntimeError("offline")
        return [answer]

    monkeypatch.setattr("prepare.gpu", rewrite)
    assert (
        prepare(CLIP, "mixed")
        == prepare(CLIP, "auto")
        == {
            "lines": [
                "Intro.",
                "For Ada, the score is 9.",
                "For Sam, the score is 7.",
                "Done.",
            ],
            "generated": False,
        }
    )


def test_different_subjects(monkeypatch):
    monkeypatch.setattr("prepare.gpu", lambda _: pytest.fail("unnecessary GPU call"))
    assert prepare("Term\tMeaning\nLatency\ttime spent waiting", "mixed")["lines"] == [
        "Latency means time spent waiting."
    ]
    assert prepare("Model,Purpose\nKokoro,everyday narration", "table")["lines"] == [
        "Kokoro is used for everyday narration."
    ]
    assert prepare("Session,Duration,Questions solved\nMorning,25 minutes,8", "table")[
        "lines"
    ] == ["The morning session lasted 25 minutes, with 8 questions solved."]
    assert prepare("Planet\tOrbital period\tMoons\nEarth\t365 days\t1")["lines"] == [
        "For Earth, the orbital period is 365 days and there is one moon."
    ]
    assert prepare("City\tTemperature\nOslo\t-5 °C")["lines"] == [
        "For Oslo, the temperature is minus 5 degrees Celsius."
    ]


def test_skip_long_and_ragged_tables():
    assert prompt_data([["Name", "Score"], ["Lee", ""]]) is None
    assert prompt_data([["Name", "Score"], ["Lee", "9", "8"]]) is None
    assert prompt_data([["Name", "Score"]] + [["Lee", "9"]] * 9) is None
    assert prompt_data([["Name", "Score"], ["x" * 900, "9"]]) is None
