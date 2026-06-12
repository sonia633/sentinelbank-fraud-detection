"""Helpers for generating human-friendly banking identifiers."""
import secrets


def generate_account_number() -> str:
    """Generate a 16-digit pseudo-IBAN-style account number."""
    body = "".join(str(secrets.randbelow(10)) for _ in range(12))
    return f"SB{body}00"
