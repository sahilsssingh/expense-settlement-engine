# Edge Cases

Cases found during design, how each is handled, and where it is
enforced. Every case here should have an automated test.

## Money
| Case | Handling | Enforced by |
|---|---|---|
| Amount cannot divide evenly (10000 paise among 3) | Integer arithmetic gives 3334, 3333, 3333; the extra paise go to the lowest member ids | Code + tests |
| Shares must add up to the expense amount | Validated before saving, and the expense and its shares are saved in one transaction | Code |
| Floating point rounding errors | All money is stored as integer paise | Design |

## Membership
| Case | Handling | Enforced by |
|---|---|---|
| Same person added to a group twice | Rejected | Database (unique pair) |
| Person added without agreeing | Membership starts pending and must be accepted | Code |
| Pending or left member included in an expense | Rejected | Code |
| Person who left is added again | Existing membership is reset to pending, no new row | Code |
| Member leaves while owing or owed money | Rejected with 409 until the net balance is zero | Code |

## Expenses
| Case | Handling | Enforced by |
|---|---|---|
| Participant belongs to a different group | Rejected | Database (pair foreign keys) |
| Same person listed twice in one expense | Rejected | Database (unique pair) |
| Payer is not among the participants | Allowed (paying for others) | Design |
| Exact split amounts do not add up to the total | Rejected with 422 | Code |
| Normal expense with amount of zero or less | Rejected | Database (check) |
| Expense is reversed twice | Rejected | Database (unique) + 409 |
| Reversal of a reversal | Rejected with 409 | Code |
| Reversal does not exactly negate the original | Rejected | Code |
| Reversal after payments were recorded | Allowed, with a warning in the interface | Design |
| Reversal while a participant is not active | Rejected with 409 until they rejoin and accept | Code |
| Reversal saved without its negated shares | Prevented by saving everything in one transaction | Code |
| Split would give someone a zero share | Rejected with 422 | Code + database (check) |

## Settlements
| Case | Handling | Enforced by |
|---|---|---|
| Payer and receiver are the same person | Rejected with 422 | Code + database |
| Payment larger than what is owed | Rejected with 409 | Code |
| Partial payment | Allowed; balances shrink | Design |
| Someone records a payment on behalf of another | Not possible; the receiver always comes from the token | Design |

## Algorithm
| Case | Handling | Tested with |
|---|---|---|
| All balances are zero | No payments | Unit test |
| Cyclic debts (A to B to C to A) | No payments | Unit test |
| Group with a single member | No payments | Unit test |
| Two members with equal balances | Ties broken by member id, so output is identical on every run | Unit test |
| Sum of all balances in a group | Always exactly zero, checked after every operation | Unit test |
| Greedy result is not always the minimum (P +7, Q +3, R +9, U -10, V -4, W -5) | Greedy gives 5 payments, the optimum is 4; documented limitation (NP-hard) | Benchmark |

## Security
| Case | Handling | Enforced by |
|---|---|---|
| Wrong username or wrong password | Same 401 message, so account existence is not revealed | Code |
| Non-member requests a group's data | 403 | Code |
| Stolen token | Short expiry limits the damage window | Design |
| Token payload is readable by anyone | Contains only user id and expiry | Design |
| Forged identity in a request body | Identity is never read from the body | Design |
| Login timing may reveal whether a username exists | Accepted limitation for version 1 | Not handled |
| Token copied before logout | Stays valid until expiry; logout only clears the browser cookie | Accepted limitation |

## Reliability: to handle during the build
* Two expenses added at the same moment.
* A user double-clicking "save" and creating a duplicate expense.
* A member leaving at the same moment an expense including them is added.
* The server failing halfway through saving an expense.