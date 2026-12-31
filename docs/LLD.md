# LLD

## Database Design (Schema)

All money columns are integers in paise. Primary keys are ids created
by the database.

### Tables
* users: who can log in.
* groups: a shared expense group.
* membership: which user is in which group, and in what state.
* expenses: one row per bill paid by one member (ledger).
* expense_shares: one row per participant's share of an expense
  (ledger).
* settlements: one row per real payment between two members (ledger).

### users
* user_id: primary key
* username: NOT NULL, UNIQUE
* name: NOT NULL
* email: NOT NULL, UNIQUE
* password_hash: NOT NULL

### groups
* group_id: primary key
* group_name: NOT NULL
* group_reason: optional

### membership
* membership_id: primary key
* user_id: NOT NULL, foreign key to users
* group_id: NOT NULL, foreign key to groups
* joined_at: optional, empty until the invitation is accepted
* left_at: optional, empty unless the member has left
* UNIQUE (user_id, group_id): one membership row per person per group
* UNIQUE (membership_id, group_id): lets other tables point at the pair

States: invited (joined_at and left_at empty), active (joined_at set,
left_at empty), left (left_at set). A person who left and is added
again has their existing row reset to invited. Rows are never deleted.

### expenses
* expense_id: primary key
* group_id: NOT NULL
* paid_by_membership_id: NOT NULL
* amount_paise: NOT NULL
* reason: optional
* created_at: NOT NULL
* reverses_expense_id: optional, UNIQUE
* Foreign key on (paid_by_membership_id, group_id) to membership
  (membership_id, group_id)
* Foreign key on (reverses_expense_id, group_id) to expenses
  (expense_id, group_id); not checked when empty
* UNIQUE (expense_id, group_id): lets shares point at the pair
* CHECK: if reverses_expense_id is empty, amount_paise is greater than
  0; if filled, amount_paise is less than 0

### expense_shares
* share_id: primary key
* expense_id: NOT NULL
* group_id: NOT NULL
* participant_membership_id: NOT NULL
* share_paise: NOT NULL
* Foreign key on (expense_id, group_id) to expenses
  (expense_id, group_id)
* Foreign key on (participant_membership_id, group_id) to membership
  (membership_id, group_id)
* UNIQUE (expense_id, participant_membership_id): a person appears
  once per expense
* CHECK: share_paise is not zero

### settlements
* settlement_id: primary key
* group_id: NOT NULL
* payer_membership_id: NOT NULL
* receiver_membership_id: NOT NULL
* amount_paise: NOT NULL, CHECK greater than 0
* created_at: NOT NULL
* Foreign key on (payer_membership_id, group_id) to membership
  (membership_id, group_id)
* Foreign key on (receiver_membership_id, group_id) to membership
  (membership_id, group_id)
* CHECK: payer_membership_id and receiver_membership_id are different

### Where rules are enforced
| Rule | Enforced by |
|---|---|
| Payer, participants and payment parties belong to the stated group | Database (pair foreign keys) |
| No duplicate membership; no duplicate person in an expense | Database (unique) |
| Sign of an expense amount; positive settlement; payer is not receiver | Database (check) |
| An expense is reversed at most once | Database (unique) |
| Member is currently active | Application code, with tests |
| Shares add up to the expense amount; reversal negates the original and its shares | Application code, inside a transaction |
| Leaving needs a zero balance; reversal needs all participants active | Application code, with tests |

Stored: users, groups, membership, expenses, shares, settlements.
Derived on every request, never stored: balances and the settlement plan.



## From Expense to Payments (Flow)

Example: Asha pays ₹900 (90000 paise) for Asha, Ravi and Mira.

| Step | Input | Output |
|---|---|---|
| 1. Split class | amount, participants | each share: 30000, 30000, 30000 |
| 2. Service | expense and shares | rows saved in one transaction |
| 3. Balances | all expenses, shares and settlements of the group | net: Asha +60000, Ravi -30000, Mira -30000 |
| 4. Simplification | net balances | Ravi pays Asha 30000, Mira pays Asha 30000 |

net = paid - share + settlements paid - settlements received

Shares add up to the expense amount. Net balances add up to zero.
Steps 3 and 4 run on every request and are not stored.
The split classes run once, when an expense is added. The algorithm reads the saved rows later, not the classes directly.



## Algorithm Design (Debt Simplification Algorithm)

### Purpose
Given the ledger of a group, produce a simplified list of payments (at most N - 1 for N people) that brings every member's balance to zero

### Graph model
The debts form a directed weighted graph. Each member is a node. A
debt is an edge pointing from the member who owes to the member who
is owed, and its weight is the amount in paise. The algorithm nets
these edges into one balance per member and rebuilds a smaller graph
with at most N - 1 edges.

### Pipeline
* ledger → balances (hash map) → heaps → payment plan.
1. Read all expenses, shares and settlements for the group.
2. Build the raw debt graph: each person is a node, each share creates
   a directed weighted edge from the participant to the payer.
3. Compute each member's net balance with a hash map, one pass over
   the rows. Balances always sum to zero.
4. Split members into two heaps: creditors (positive balance) and
   debtors (negative balance), each ordered so the largest amount is
   on top. Ties are broken by member id so the output is
   deterministic.
5. Repeat until a heap is empty: take the top creditor and top debtor;
   the debtor pays the smaller of the two amounts; push back whoever
   still has a remainder.
6. Return the payments as the simplified graph, plus a plain-language
   step list explaining each payment.

### Balance rules
One pass over the group's rows, using a hash map from member id to
balance. A member missing from the map starts at 0.

| Row | Effect |
|---|---|
| Expense (payer, amount) | payer + amount |
| Share (participant, share) | participant - share |
| Settlement (payer, receiver, amount) | payer + amount, receiver - amount |

Reversal rows are expenses and shares with negative values, so the
same rules cancel the original automatically.

### Worked example

#### Part 1: an expense, then a settlement
Mira pays 600 for a cab, shared by Mira 300 and Ravi 300. Then Ravi
pays Mira 100.

| Row processed | Map afterward |
|---|---|
| start | {} |
| Expense: Mira paid 600 | {Mira: +600} |
| Share: Mira 300 | {Mira: +300} |
| Share: Ravi 300 | {Mira: +300, Ravi: -300} |
| Settlement: Ravi pays Mira 100 | {Mira: +200, Ravi: -200} |

Result: Ravi pays Mira 200.

#### Part 2: continuing from Part 1
Ravi pays 200 for snacks, shared by Mira 100 and Ravi 100.

| Row processed | Map afterward |
|---|---|
| start (from Part 1) | {Mira: +200, Ravi: -200} |
| Expense: Ravi paid 200 | {Mira: +200, Ravi: 0} |
| Share: Mira 100 | {Mira: +100, Ravi: 0} |
| Share: Ravi 100 | {Mira: +100, Ravi: -100} |

Result: Ravi pays Mira 100. The balances sum to zero.

### Properties
* Guarantees at most N - 1 payments for N members with non-zero
  balances, since every payment settles at least one member.
* Time: O(R) to compute balances, where R is the number of ledger
  rows in the group, plus O(N log N) for matching.
* Space: O(N) for the balance map and the heaps.
* Not guaranteed minimal. Finding the true minimum is NP-hard, so an
  exact solver is only an option for small groups.
* All amounts are integers in paise.
* Example where greedy is not minimal: balances P +7, Q +3, R +9,
  U -10, V -4, W -5 give 5 payments by greedy, but 4 are possible by
  settling {P, Q, U} and {R, V, W} separately.

### Edge cases to test
* All balances zero: no payments.
* Cyclic debts (A owes B, B owes C, C owes A): no payments.
* A group with one member.
* Partial settlements: balances shrink and the plan shrinks.
* A reversed expense: balances return to what they were.
* Equal balances: the plan is identical on every run.
* After any operation, the sum of all balances is exactly zero.



## Class Design (Strategy Pattern)

### Layers

| Layer | Its one job | Project example |
|---|---|---|
| Routes (API) | Receive the request, check the login token, call the service, return the response | "POST an expense" |
| Schemas | Describe and validate the shape of incoming and outgoing data | An expense payload with positive integers |
| Services | Business rules and workflows | Check members are active, run the split strategy, check shares sum to the total, save in one transaction |
| Models / database layer | The tables as Python objects, and the code that reads and writes them | Expense, Membership |
| Algorithm module | Pure calculation, with no database and no web code | Net balances, then heaps, then payments |

Why: each layer can be tested on its own. The algorithm is tested
with plain numbers, the services with test data, and the routes with
simulated requests.

### Strategy Pattern

The Strategy pattern is a way of using OOP tools, abstract
classes and polymorphism (in my project), to solve a problem that keeps repeating:
having several interchangeable ways to do the same thing.

#### The problem in this project
An expense can be split in several ways: equally, by exact amounts,
and later by percentage. A single function with an if/else chain for
each split type means every new rule requires editing code that
already works, which risks breaking the existing rules.

#### Why the Strategy pattern
* Each split rule becomes its own class that implements one shared
  method, so rules are interchangeable to the code that uses them.
* A new rule is a new class. Existing rules are never modified.
* The service picks the rule from the split type in the request and
  calls the same method, without knowing which class it received.

#### What happens when it is implemented
* An abstract base class declares the shared split method.
  EqualSplit and ExactSplit each implement it.
* Each rule can be unit tested in isolation.
* Equal split works in integer paise, and leftover paise go one each
  to the lowest member ids, so results are deterministic.
* Shares are computed once, when the expense is created, and stored,
  so changing a rule later never alters existing ledger entries.

### Flow: a user adds an expense

Route
  verifies the login token and extracts the user
        ↓
Schema
  checks the data shape: amount is a positive integer, participants
  are listed, the split type is known
        ↓
Service
  checks the payer and all participants are active members of the
  group, picks the split strategy and computes the shares, checks
  the shares add up to the amount, and starts a transaction
        ↓
Models
  write the expense row and every share row
        ↓
Service
  commits the transaction, or rolls everything back if any step
  failed
        ↓
Route
  returns the saved expense in the response

#### Example: one request, followed through

```
Request
  -> Route matches the address
  -> Token check, and Schema (ExpenseCreate)   done by FastAPI
  -> Route function calls the service
  -> Service (create_expense)
         1-3. check payer and participants in the database
         4.   use the split class  ->  get shares
         5.   check the sum
         6.   save and commit
         7.   build ExpenseResponse
  -> Route -> reply
```

Asha sends:

```json
{ "amount_paise": 90000, "split_type": "equal",
  "participants": [ {"membership_id": 1}, {"membership_id": 2}, {"membership_id": 3} ] }
```

| Stage | What it does |
|---|---|
| Schema | Is the amount a positive number? Is split_type "equal" or "exact"? Is the list non-empty? |
| Service | Are members 1, 2 and 3 really active in this group? |
| Service → split class | EqualSplit([1, 2, 3]).calculate_shares(90000) |
| Split class | Returns {1: 30000, 2: 30000, 3: 30000} |
| Service | Saves one expense and three shares |



## API Design (endpoints)

### Conventions
* Data is JSON. All money values are whole numbers in paise.
* Every endpoint except register, login and logout requires the
  access_token cookie (HttpOnly).
* The caller's identity always comes from the token, never from the
  URL or the request body.
* Status codes: 200 OK, 201 Created, 401 not logged in, 403 logged in
  but not allowed, 404 not found, 409 conflicts with current state,
  422 invalid data.
* Errors return a JSON message explaining the problem.
* Lists are returned in full, with no pagination in version 1.


### How errors reach the user

At startup, `main.py` calls:

```python
register_error_handlers(app)
```

Example: Ravi tries to reverse Asha's expense.

| Step | Where | What happens |
|---|---|---|
| 1 | Route `reverse` | Calls `reverse_expense(...)` |
| 2 | Service | `raise NotPayer("Only the payer can reverse this expense")` |
| 3 | Service | Stops immediately |
| 4 | Route | Has no `try`, so it stops too |
| 5 | **FastAPI**, which called the route | Catches the error and looks up `NotPayer` in its notes |
| 6 | `handle_service_error` | `STATUS_CODES[NotPayer]` gives 403 |
| 7 | Ravi | Gets 403, `{"detail": "Only the payer can reverse this expense"}` |

Why the imports go one way:

```
main.py  ->  errors.py  ->  services (to get the error classes)
```

Register and login are the exception: their routes use `try/except`.


### Auth and users

#### 1. Register
POST /auth/register
Body: username, name, email, password
Success: 201, returns the new user (never the password)
Errors: 409 username or email already taken, 422 invalid data

#### 2. Log in
POST /auth/login
Body: username, password
Success: 204, sets the access_token cookie
Errors: 401 wrong username or password (same message for both),
        422 invalid data

#### 2a. Log out
POST /auth/logout
Body: none
Success: 204, clears the access_token cookie
Errors: none

#### 3. Current user
GET /users/me
Success: 200, returns user_id, username, name, email
Errors: 401

### Groups and membership

#### 4. Create group
POST /groups
Body: group_name, optional group_reason
Success: 201, returns the group. The creator becomes its first active
         member.
Errors: 401, 422

#### 5. List my groups
GET /groups
Success: 200, the groups where I am an active member (empty list if none)
Errors: 401

#### 6. List my pending invitations
GET /invitations
Success: 200, the groups where my membership is pending
Errors: 401

#### 7. Group details
GET /groups/{group_id}
Success: 200, returns the group
Errors: 401, 403 not an active member, 404 group not found

#### 8. List members
GET /groups/{group_id}/members
Success: 200, members with their status (invited, active, left)
Errors: 401, 403, 404

#### 9. Add a member
POST /groups/{group_id}/members
Body: username
Success: 201, creates a pending membership. If the person previously
         left, their existing membership is reset to pending.
Errors: 401, 403 caller is not an active member,
        404 group or username not found,
        409 already active or already invited, 422

#### 10. Accept invitation
POST /groups/{group_id}/members/me/accept
Body: none
Success: 200
Errors: 401, 404 no pending invitation for me, 409 already active

#### 11. Leave group
POST /groups/{group_id}/members/me/leave
Body: none
Success: 200
Errors: 401, 403 not an active member, 404 group not found,
        409 net balance is not zero

### Expenses

#### 12. List expenses
GET /groups/{group_id}/expenses
Success: 200, each expense with its payer, amount, reason, time,
         shares, and whether it reverses or is reversed by another
Errors: 401, 403, 404

#### 13. Add an expense
POST /groups/{group_id}/expenses
Body: amount_paise, optional reason, split_type ("equal" or "exact"),
      participants (a list of member ids; for an exact split each
      entry also has its amount_paise)
The payer is always the logged-in user.
Success: 201, returns the saved expense with its computed shares
Errors: 401, 403 not an active member, 404 group not found,
        422 amount not positive, empty or duplicate participants,
        participant not an active member of the group, unknown split
        type, or exact amounts that do not add up to the total

#### 14. Reverse an expense
POST /groups/{group_id}/expenses/{expense_id}/reversal
Body: none
Only the member who paid the expense can reverse it.
Success: 201, returns the reversal entry
Errors: 401, 403 not the payer, 404 group or expense not found,
        409 already reversed, the expense is itself a reversal, or any
        participant of the expense is not currently an active member
Note: the interface warns the user before reversing when payments
      have been recorded after the expense. It can compare the
      expense's time with the list from endpoint 18.

### Settlement

#### 15. Full group settlement plan
GET /groups/{group_id}/settlement
Success: 200, returns every member's net balance, the simplified list
         of payments (payer, receiver, amount_paise), and the
         plain-language steps explaining how they were derived
Errors: 401, 403, 404

#### 16. My settlement
GET /groups/{group_id}/settlement/me
Success: 200, returns my net balance, the payments I should make, and
         the payments I should receive
Errors: 401, 403, 404

#### 17. Record a payment
POST /groups/{group_id}/settlements
Body: paid_by (member id), amount_paise
The receiver is always the logged-in user.
Success: 201, returns the settlement
Errors: 401, 403, 404,
        409 amount exceeds what the payer owes or what the receiver
        is owed,
        422 amount not positive, payer is the receiver, or payer is
        not an active member

#### 18. List recorded payments
GET /groups/{group_id}/settlements
Success: 200
Errors: 401, 403, 404

### Notes
* No endpoint uses PUT, PATCH or DELETE. The ledger is append-only,
  and changes to membership are modelled as actions.
* Endpoints 15 and 16 are calculated from the ledger on every request
  and nothing they return is stored.