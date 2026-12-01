from ariadne.uri import mint_uri


def test_mint_uri_aws_rds():
    assert mint_uri("aws", "123456789012", "rds", "prod-core-db") == (
        "urn:ecaskp:aws:123456789012:rds:prod-core-db"
    )


def test_mint_uri_rejects_empty_part():
    import pytest

    with pytest.raises(ValueError):
        mint_uri("aws", "", "rds")


def test_mint_uri_rejects_empty_kind():
    import pytest

    with pytest.raises(ValueError):
        mint_uri("", "x")


def test_mint_uri_requires_at_least_one_opaque_part():
    import pytest

    with pytest.raises(ValueError):
        mint_uri("aws")