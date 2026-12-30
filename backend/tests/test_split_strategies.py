import pytest

from split_strategies import EqualSplit, ExactSplit, InvalidSplit


def test_equal_split_divides_evenly():
    assert EqualSplit([1, 2, 3]).calculate_shares(90000) == {1: 30000, 2: 30000, 3: 30000}


def test_extra_paisa_goes_to_lowest_id():
    assert EqualSplit([3, 1, 2]).calculate_shares(10000) == {1: 3334, 2: 3333, 3: 3333}


@pytest.mark.parametrize("ids, amount", [([], 100), ([1, 1, 2], 100), ([1, 2, 3], 2)])
def test_equal_split_rejects_bad_input(ids, amount):
    with pytest.raises(InvalidSplit):
        EqualSplit(ids).calculate_shares(amount)


def test_exact_split_returns_given_amounts():
    assert ExactSplit({1: 50000, 2: 40000}).calculate_shares(90000) == {1: 50000, 2: 40000}


@pytest.mark.parametrize("shares", [{}, {1: 50000, 2: 30000}, {1: 90000, 2: 0}, {1: 100000, 2: -10000}])
def test_exact_split_rejects_bad_input(shares):
    with pytest.raises(InvalidSplit):
        ExactSplit(shares).calculate_shares(90000)