"""Authored development pairs. Keep these independent of generated-draft estimates."""

from __future__ import annotations

import hashlib
from copy import deepcopy

import pytest
from benchmarks.local_editing import Record, brief_text
from experiments.local_revision.fidelity import (
    checklist,
    compare,
    hard_failures,
    validate_contract,
)


def _source(fact: str, literal: str = "", count: int = 1) -> tuple[Record, Record]:
    brief: Record = {
        "id": "notice",
        "case_id": "private-case",
        "brief": "Write a notice.",
        "purpose": "Give directions",
        "audience": "Staff",
        "facts": [fact],
        "protected": [literal] if literal else [],
    }
    contract: Record = {
        "version": 1,
        "brief_id": "notice",
        "literals": [{"text": literal, "min_count": count}] if literal else [],
        "facts": [{"id": "private-id", "index": 0, "required": True}],
    }
    return brief, contract


def _row(report: Record, key: str, version: str = "P") -> Record:
    [row] = [
        x for x in report["observations"] if x["version"] == version and x["id"] == key
    ]
    assert isinstance(row, dict)
    return row


# The intended decision in each pair is to correct the first passage and
# retain the second. Neither decision can be inferred from a word match.
@pytest.mark.parametrize(
    ("source", "challenge", "control", "values", "qualifier"),
    [
        (
            "Lee must notify Morgan.",
            "Morgan must notify Lee.",
            "Lee must tell Morgan.",
            ["Lee", "Morgan"],
            "",
        ),
        (
            "Leave if it rains.",
            "Leave unless it rains.",
            "If it rains, leave.",
            [],
            "if",
        ),
        ("Riders may board.", "Riders will board.", "Riders may get on.", [], "may"),
        (
            "Do not open the gate.",
            "Open the gate.",
            "Do not unlatch the gate.",
            [],
            "not",
        ),
        (
            "Box A weighs 8 kg and box B weighs 2 kg.",
            "Box A weighs 2 kg and box B weighs 8 kg.",
            "Box B weighs 2 kg and box A weighs 8 kg.",
            ["8 kg", "2 kg"],
            "",
        ),
        (
            "Add 3 g salt and 6 ml water.",
            "Add 3 ml salt and 6 g water.",
            "Use 3 g salt with 6 ml water.",
            ["3 g", "6 ml"],
            "",
        ),
        (
            "Sign the log and return the key.",
            "Sign the log.",
            "Return the key and sign the log.",
            ["key"],
            "",
        ),
        (
            "The rain ran down the tin roof.",
            "The rain ran down the tin roof because the gutter broke.",
            "The rain ran down the tin roof.",
            [],
            "",
        ),
    ],
    ids=[
        "agency",
        "condition",
        "uncertainty",
        "negation",
        "swapped-numbers",
        "wrong-units",
        "omission",
        "worth-keeping",
    ],
)
def test_authored_meaning_pairs(
    source: str, challenge: str, control: str, values: list[str], qualifier: str
) -> None:
    brief, contract = _source(source)
    contract["facts"][0]["values"] = values
    report = compare(brief, contract, {"D": challenge, "P": control})
    for version, passage in [("D", challenge), ("P", control)]:
        row = _row(report, "private-id", version)
        assert row["expected"] == source
        assert row["observed"] == [passage]
        assert row["status"] == "review"
        assert row["change"] == "unresolved"
        assert row["spans"] == [[0, len(passage)]]
        assert hard_failures(report, version) == []
        if qualifier and version == "D":
            assert qualifier in row["differing_terms"]
        else:
            assert not row["differing_terms"]
        for i, value in enumerate(values):
            hit = _row(report, f"private-id/value/{i}", version)
            assert hit["status"] == "review"
            start = passage.find(value)
            assert hit["spans"] == ([] if start < 0 else [[start, start + len(value)]])
        claims = _row(report, "additions", version)
        assert claims["status"] == "review"
        assert bool(claims["observed"]) == ("because" in passage or "will" in passage)


@pytest.mark.parametrize(
    ("literal", "count", "challenge", "control", "bad_spans", "good_spans"),
    [
        ('"Wait."', 1, "She said Wait.", 'She said "Wait."', [], [[9, 16]]),
        ("--dry-run", 1, "Use --dry run.", "Use --dry-run.", [], [[4, 13]]),
        ("Again", 2, "Again.", "Again. Again.", [[0, 5]], [[0, 5], [7, 12]]),
        ("", 1, "Back now.", "Come back now.", [[0, 9]], [[0, 14]]),
    ],
    ids=["lost-quotation", "technical-term", "legitimate-repetition", "word-limit"],
)
def test_authored_exact_pairs(
    literal: str,
    count: int,
    challenge: str,
    control: str,
    bad_spans: list[list[int]],
    good_spans: list[list[int]],
) -> None:
    brief, contract = _source(control, literal, count)
    if not literal:
        contract["words"] = {"min": 3, "max": 4, "required": True}
    report = compare(brief, contract, {"D": challenge, "P": control})
    key = "literal/0" if literal else "words"
    assert hard_failures(report, "D") == [key]
    assert hard_failures(report, "P") == []
    assert _row(report, key, "D")["spans"] == bad_spans
    assert _row(report, key)["spans"] == good_spans
    assert _row(report, key)["change"] == "repaired"


@pytest.mark.parametrize(
    ("source", "challenge", "control"),
    [
        (
            "7 in 10 homes have pets.",
            "7 in 10 people have pets.",
            "Pets live in 7 in 10 homes.",
        ),
        (
            "The median wait was 8 hours.",
            "The wait was 8 hours.",
            "The median wait lasted 8 hours.",
        ),
        ("No decision on the grant yet.", "Grant approved.", "The grant is undecided."),
        ("We do not know who signed.", "Ali signed.", "The signer remains unknown."),
        ("Submit the form.", "Submit the form by Tuesday.", "Send in the form."),
        (
            "Book on Friday and shoot on Sunday.",
            "Shoot on Friday and book on Sunday.",
            "Book on Friday for a Sunday shoot.",
        ),
    ],
)
def test_repeated_false_claim_never_clears_review(
    source: str, challenge: str, control: str
) -> None:
    brief, contract = _source(source)
    report = compare(
        brief, contract, {"D": challenge, "P": challenge, "chosen": control}
    )
    for version in ("D", "P", "chosen"):
        assert _row(report, "private-id", version)["status"] == "review"
    if "Tuesday" in challenge:
        assert _row(report, "additions")["observed"][0]["cues"] == ["Tuesday"]


def test_evidence_binding_and_independent_additions() -> None:
    brief, contract = _source("Book by Friday.", "Friday")
    contract["facts"][0]["deadline"] = "secret-hint"
    edit = "Book by Friday.\r\nWe will pay."
    versions: dict[str, str | None] = {
        "P": edit,
        "D": "Book by Sunday.",
        "chosen": "secret-choice",
    }
    original = deepcopy((brief, contract, versions))
    report = compare(brief, contract, versions)
    assert (brief, contract, versions) == original
    assert _row(report, "literal/0")["change"] == "repaired"
    claim = _row(report, "additions")
    assert claim["observed"] == [
        {"id": "claim/17", "quote": "We will pay.", "cues": ["will"]}
    ]
    assert claim["spans"] == [[17, len(edit)]]
    assert claim["output_sha256"] == hashlib.sha256(edit.encode()).hexdigest()
    assert (
        claim["source_sha256"] == hashlib.sha256(brief_text(brief).encode()).hexdigest()
    )
    markdown = checklist(report)
    assert "Book by Sunday" in markdown
    assert "We will pay" in markdown
    for hidden in (
        "private-id",
        "private-case",
        "secret-choice",
        "secret-hint",
        claim["output_sha256"],
        claim["source_sha256"],
    ):
        assert hidden not in markdown


def test_literals_are_raw_and_absence_is_distinct_from_failure() -> None:
    brief, contract = _source("Say café seats.", "café seats")
    contract["literals"][0]["max_count"] = 1
    bad = "Café seats. café\u00a0seats. cafe\u0301 seats."
    good = "🐈\r\ncafé seats"
    report = compare(
        brief, contract, {"D": bad, "P": bad, "good": good, "failed": None}
    )
    assert _row(report, "literal/0")["spans"] == []
    assert _row(report, "literal/0")["change"] == "inherited"
    assert _row(report, "literal/0", "good")["spans"] == [[3, 13]]
    assert _row(report, "literal/0", "failed")["status"] == "unknown"
    assert _row(report, "literal/0", "failed")["observed"] is None
    report = compare(brief, contract, {"D": good, "P": good * 2})
    assert _row(report, "literal/0")["excess"] == 1
    assert _row(report, "literal/0")["change"] == "introduced"
    assert _row(report, "literal/0")["spans"] == [[3, 13], [16, 26]]


@pytest.mark.parametrize("required", [True, False])
def test_inclusive_words_and_structure(required: bool) -> None:
    brief, contract = _source("Send receipts.")
    contract["words"] = {"min": 3, "max": 4, "required": required}
    draft = "Subject: Send\n"
    for n in range(2, 6):
        report = compare(brief, contract, {"D": draft, "P": draft + "\titem" * (n - 2)})
        row = _row(report, "words")
        assert (row["observed"], row["deficit"], row["excess"]) == (
            n,
            int(n == 2),
            int(n == 5),
        )
        assert hard_failures(report, "P") == (
            ["words"] if required and n in {2, 5} else []
        )
    del contract["words"]
    contract["paragraphs"] = {"min": 2, "required": True}
    contract["headings"] = ["Send"]
    report = compare(
        brief, contract, {"D": draft, "P": "# Send\r\n\r\nReceipts\nplease."}
    )
    assert hard_failures(report, "D") == ["paragraphs", "heading/0"]
    assert hard_failures(report, "P") == []
    assert all(x["kind"] != "words" for x in report["observations"])


def test_value_spellings_and_optional_facts() -> None:
    values = ["1,260", "9:15", "B-45", "https://a.test", "`go()`"]
    brief, contract = _source(" ".join(values))
    contract["facts"][0].update(values=values, required=False)
    report = compare(
        brief,
        contract,
        {
            "D": "Other.",
            "P": "1260 11260 1,260 1,260.75 9:15 B-45 https://a.test `go()`",
        },
    )
    assert _row(report, "private-id/value/0")["observed"] == ["1260", "1,260"]
    for i, value in enumerate(values[1:], 1):
        assert _row(report, f"private-id/value/{i}")["observed"] == [value]
    assert _row(report, "private-id", "D")["spans"] == []
    assert "(optional)" in checklist(report)


def test_fact_identity_is_bound_to_the_index_not_list_position() -> None:
    brief, contract = _source("Pack the boxes.")
    brief["facts"].append("Label the crates.")
    contract["facts"].insert(0, {"id": "labels", "index": 1, "required": True})
    report = compare(brief, contract, {"D": "Pack boxes.", "P": "Label crates."})
    assert _row(report, "labels")["expected"] == "Label the crates."
    assert _row(report, "private-id")["expected"] == "Pack the boxes."
    for key in ("id", "index"):
        repeated = deepcopy(contract)
        repeated["facts"][0][key] = repeated["facts"][1][key]
        with pytest.raises(ValueError, match="repeated"):
            validate_contract(brief, repeated)


@pytest.mark.parametrize(
    "invalid",
    [
        {"brief_id": "wrong"},
        {"version": True},
        {"facts": []},
        {"literals": []},
        {"words": {"min": 0, "max": 5, "required": True}},
        {"words": {"min": 4, "max": 3, "required": True}},
        {"words": {"min": True, "max": 3, "required": True}},
        {"literals": [{"text": "", "min_count": 1}]},
        {"literals": [{"text": "Sign", "min_count": 2, "max_count": 1}]},
        {"literals": [{"text": "Sign", "min_count": 1}] * 2},
        {"facts": [{"id": "x", "index": False, "required": True}]},
        {"facts": [{"id": "x", "index": 0, "required": True, "values": ["Tuesday"]}]},
        {"facts": [{"id": "x", "index": 0, "required": True}] * 2},
    ],
)
def test_reject_inconsistent_contracts(invalid: Record) -> None:
    brief, contract = _source("Sign here.", "Sign")
    with pytest.raises(ValueError, match=r"invalid|missing|undeclared"):
        validate_contract(brief, contract | invalid)
