# MVP Scope: Graph-Based Expense Settlement and Ledger Engine

## Goal
A web app where friends create groups, record shared expenses in an
immutable ledger, and get a simplified list of payments (at most N - 1 for N people) that settles everyone to zero.

## In scope (Version 1)
1. A user can register and log in.
2. A user can create a group and invite existing users to it by
   username. An invited person must accept before they join.
3. A group member can add an expense: who paid, how much, who shared
   it, and a note describing what it was for. The payer is always
   the logged-in member.
4. An expense can be split equally or by exact amounts, among the
   participants chosen for that expense.
5. Expenses are stored in an immutable ledger (no editing or
   deleting; corrections are new entries).
6. By default, a user sees only their own payments (who they should
   pay and who should pay them). A separate option shows the full
   group settlement.
7. A user can record a payment they received. This adds a settlement
   entry to the ledger; no real money moves through the app.
8. A plain-language, step-by-step list explains how the debts were
   simplified.
9. A user can see their pending invitations and accept them.
10. A member can leave a group when their net balance is zero, and can
    rejoin if invited again.
11. The member who paid an expense can reverse it.

## Out of scope (Version 2)
- Real email invitations
- Notifications
- Animated graph visualization
- AI receipt parsing
- Proof photo uploads (needs file storage)
- Percentage and other split types
- Two-step payment confirmation (payer reports, receiver confirms)
- Pagination of long lists
- Optional exact minimum-payment solver for small groups
- Equal login response time for unknown usernames and wrong passwords
- Server-side token revocation on logout
- Add members while creating a group, in one request