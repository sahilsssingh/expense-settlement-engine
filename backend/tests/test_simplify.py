import pytest

from simplify import simplify_debts


def test_example_group():
    result = simplify_debts({1: 500, 2: 100, 3: -400, 4: -200})
    assert result == [(3, 1, 400), (4, 1, 100), (4, 2, 100)]


def test_settled_members_need_no_payment():
    assert simplify_debts({1: 0, 2: 0}) == []
    assert simplify_debts({7: 0}) == []


def test_unbalanced_input_is_rejected():
    with pytest.raises(ValueError):
        simplify_debts({1: 500, 2: -400})


def test_payments_clear_everyone_within_n_minus_1():
    balances = {1: 700, 2: 300, 3: 900, 4: -1000, 5: -400, 6: -500}
    payments = simplify_debts(balances)

    for payer, receiver, amount in payments:
        assert amount > 0
        balances[payer] += amount
        balances[receiver] -= amount

    assert all(value == 0 for value in balances.values())
    assert len(payments) <= 5