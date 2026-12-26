from security import hash_password, verify_password

def test_a_not_equal_b():
    a = hash_password("goa2026")
    b = hash_password("goa2026")

    assert verify_password(a, "goa2026")
    assert verify_password(b, "goa2026")

    assert a != b

def test_wrong_pass_is_rejected():
    a = hash_password("goa2026")

    assert not verify_password(a, "bangalore2026")
