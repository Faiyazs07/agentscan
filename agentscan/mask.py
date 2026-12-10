"""Masking for secret values so they never appear in full in any output."""


def mask_secret(value, keep=4):
    """Keep a short prefix to help identify the key type, hide the rest.

    >>> mask_secret("ghp_abcdefghijklmnop")
    'ghp_****************'
    """
    if len(value) <= keep * 2:
        return "*" * len(value)
    return value[:keep] + "*" * (len(value) - keep)
