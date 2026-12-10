import re

from agentscan.registry import BY_ID, BY_NAME, RULES


def test_ids_and_names_are_unique():
    assert len(BY_ID) == len(RULES)
    assert len(BY_NAME) == len(RULES)


def test_ids_have_stable_format():
    assert all(re.fullmatch(r"AS\d{3}", r.id) for r in RULES)


def test_severities_are_known():
    assert {r.severity for r in RULES} <= {"low", "medium", "high"}
