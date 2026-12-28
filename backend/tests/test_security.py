from security import hash_password, verify_password, create_access_token, decode_access_token

def test_a_not_equal_b():
    a = hash_password("goa2026")
    b = hash_password("goa2026")

    assert verify_password(a, "goa2026")
    assert verify_password(b, "goa2026")

    assert a != b

def test_wrong_pass_is_rejected():
    a = hash_password("goa2026")

    assert not verify_password(a, "bangalore2026")


def test_token_works():
    token = create_access_token(5)
    assert 5 == decode_access_token(token)

def test_changed_token_rejection():
    token = create_access_token(5)
    copy = token + "x"
    assert decode_access_token(copy) is None