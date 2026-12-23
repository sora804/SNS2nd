from app.infra.token_tools import SecureRefreshTokenGenerator, Sha256TokenHasher


def test_hash_is_deterministic_and_hides_raw_value() -> None:
    """
    同じ入力は同じハッシュになり、生の値は含まれない
    @param なし
    @return None
    """

    hasher = Sha256TokenHasher()

    assert hasher.hash("secret") == hasher.hash("secret")
    assert "secret" not in hasher.hash("secret")


def test_hash_differs_for_different_input() -> None:
    """
    違う入力は違うハッシュになる
    @param なし
    @return None
    """

    hasher = Sha256TokenHasher()

    assert hasher.hash("a") != hasher.hash("b")


def test_generate_returns_unique_nonempty_tokens() -> None:
    """
    生成するトークンは空でなく、毎回異なる
    @param なし
    @return None
    """

    generator = SecureRefreshTokenGenerator()

    first, second = generator.generate(), generator.generate()

    assert first
    assert first != second
