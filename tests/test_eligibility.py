"""Tests for eligibility criteria parsing."""

from __future__ import annotations

from trialmap.eligibility import parse_eligibility


def test_standard_both_headers() -> None:
    text = (
        "Inclusion Criteria:\n"
        "- Age >= 18 years\n"
        "- Histologically confirmed NSCLC\n\n"
        "Exclusion Criteria:\n"
        "1. Brain metastases\n"
        "2. Prior immunotherapy"
    )
    res = parse_eligibility(text)
    assert res["parse_case"] == "both"
    assert res["criteria_parsed"] is True
    assert "Age >= 18 years" in res["inclusion_text"]
    assert "Brain metastases" not in res["inclusion_text"]
    assert "Brain metastases" in res["exclusion_text"]


def test_reversed_order() -> None:
    text = (
        "Exclusion Criteria:\n"
        "- Pregnant women\n\n"
        "Inclusion Criteria:\n"
        "- Adult patients"
    )
    res = parse_eligibility(text)
    assert res["parse_case"] == "both"
    assert res["criteria_parsed"] is True
    assert res["inclusion_text"] == "Adult patients"
    assert res["exclusion_text"] == "Pregnant women"


def test_markdown_style_headers() -> None:
    text = (
        "### Key Inclusion Criteria:\n"
        "* Stage IIIB or IV\n"
        "**Key Exclusion Criteria:**\n"
        "* Active infection"
    )
    res = parse_eligibility(text)
    assert res["parse_case"] == "both"
    assert res["criteria_parsed"] is True
    assert res["inclusion_text"] == "Stage IIIB or IV"
    assert res["exclusion_text"] == "Active infection"


def test_only_inclusion() -> None:
    text = "Inclusion Criteria:\n- ECOG 0-1\n- Written informed consent"
    res = parse_eligibility(text)
    assert res["parse_case"] == "incl_only"
    assert res["criteria_parsed"] is True
    assert "ECOG 0-1" in res["inclusion_text"]
    assert res["exclusion_text"] == ""


def test_only_exclusion() -> None:
    text = "Exclusion Criteria:\n- Prior chemotherapy"
    res = parse_eligibility(text)
    assert res["parse_case"] == "excl_only"
    assert res["criteria_parsed"] is False
    assert res["inclusion_text"] == ""
    assert res["exclusion_text"] == "Prior chemotherapy"


def test_no_headers() -> None:
    text = "Patients must be 18 or older and have measurable disease."
    res = parse_eligibility(text)
    assert res["parse_case"] == "none"
    assert res["criteria_parsed"] is False
    assert res["inclusion_text"] == ""
    assert res["exclusion_text"] == ""
    assert res["raw_text"] == text


def test_empty_and_none() -> None:
    for val in (None, "", "   \n  "):
        res = parse_eligibility(val)
        assert res["parse_case"] == "none"
        assert res["criteria_parsed"] is False
        assert res["inclusion_text"] == ""
        assert res["exclusion_text"] == ""


def test_header_word_inside_sentence_does_not_split() -> None:
    text = (
        "Inclusion Criteria:\n"
        "- Patients who meet the exclusion criteria of the companion study are eligible.\n"
        "Exclusion Criteria:\n"
        "- Uncontrolled hypertension"
    )
    res = parse_eligibility(text)
    assert res["parse_case"] == "both"
    assert "companion study" in res["inclusion_text"]
    assert res["exclusion_text"] == "Uncontrolled hypertension"
