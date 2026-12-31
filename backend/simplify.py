import heapq

def simplify_debts(balances: dict[int, int]) -> list[tuple[int, int, int]]:
    """balances: {membership_id: net_paise}
    returns: [(payer_id, receiver_id, amount_paise), ...]
    """

    transactions = []
    
    creditors = []
    debtors = []
    total = 0
    for key, value in balances.items():
        if value > 0:
            creditors.append((-value, key))
        elif value < 0:
            debtors.append((value, key))
    
        total += value
    
    if total != 0:
        raise ValueError("Balances don't add up to zero")

    heapq.heapify(creditors)
    heapq.heapify(debtors)

    while creditors and debtors:
        credit = heapq.heappop(creditors)
        credit_value = -credit[0]
        debit = heapq.heappop(debtors)
        debit_value = -debit[0]

        min_amount = min(credit_value, debit_value)
        transactions.append((debit[1], credit[1], min_amount))

        credit_value -= min_amount
        if credit_value > 0:
            heapq.heappush(creditors, (-credit_value, credit[1]))

        debit_value -= min_amount
        if debit_value > 0:
            heapq.heappush(debtors, (-debit_value, debit[1]))
    
    return transactions