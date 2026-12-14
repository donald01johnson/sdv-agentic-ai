from __future__ import annotations

import pytest

from speech.input_gate import (
    EMPTY_TRANSCRIPT_REASON,
    evaluate_voice_input,
    normalize_transcript,
    require_voice_input,
)


def test_normalize_transcript_collapses_whitespace():
    assert normalize_transcript(
        "  The   vehicle\nsystem\tis ready.  "
    ) == "The vehicle system is ready."


def test_normalize_transcript_rejects_non_string():
    with pytest.raises(TypeError, match="transcript"):
        normalize_transcript(None)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "transcript",
    [
        "",
        " ",
        "\n",
        "\t",
        "   \n\t  ",
    ],
)
def test_empty_voice_input_is_rejected(transcript):
    decision = evaluate_voice_input(transcript)

    assert decision.accepted is False
    assert decision.transcript is None
    assert decision.reason == EMPTY_TRANSCRIPT_REASON


def test_usable_voice_input_is_accepted():
    decision = evaluate_voice_input(
        "  The vehicle diagnostic system is operating normally.  "
    )

    assert decision.accepted is True
    assert decision.transcript == (
        "The vehicle diagnostic system is operating normally."
    )
    assert decision.reason is None


def test_require_voice_input_returns_normalized_text():
    transcript = require_voice_input(
        "Set   the cabin temperature to 22 degrees."
    )

    assert transcript == (
        "Set the cabin temperature to 22 degrees."
    )


@pytest.mark.parametrize(
    "transcript",
    [
        "",
        "   ",
        "\n\t",
    ],
)
def test_require_voice_input_fails_closed(transcript):
    with pytest.raises(
        ValueError,
        match="no usable transcript",
    ):
        require_voice_input(transcript)


def test_rejected_input_cannot_be_handed_downstream():
    downstream_calls: list[str] = []

    def downstream(text: str) -> None:
        downstream_calls.append(text)

    transcript = ""

    decision = evaluate_voice_input(transcript)

    if decision.accepted:
        downstream(require_voice_input(transcript))

    assert decision.accepted is False
    assert downstream_calls == []
