from agentscan.mask import mask_secret


def test_keeps_prefix_and_length():
    assert mask_secret("ghp_abcdefghijklmnop") == "ghp_" + "*" * 16


def test_short_values_fully_hidden():
    assert mask_secret("abc123") == "******"


def test_never_returns_the_input():
    for v in ["AKIAAAAAAAAAAAAAAAAA", "sk-" + "x" * 40, "12345678", "123456789"]:
        assert mask_secret(v) != v
