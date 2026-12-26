from app.retrieval.tokenization import tokenize


def test_tokenization_is_casefolded_and_unicode_aware() -> None:
    assert tokenize("MFA mfa café 2026") == ["mfa", "mfa", "café", "2026"]
