# Architecture Decision Log (HLD)

### Decision 1: Debt simplification is computed on demand on the server

**Options considered:**

* Compute in the browser: rejected, the client cannot be trusted
  with financial logic.
* Compute on the server on every request: chosen.
* Compute once on the server and store the result: rejected for MVP.

**Why I chose this:**

* The ledger is the single source of truth; results are derived, so
  they can never go stale.
* No extra table to keep in sync, which lowers the risk of wrong
  money values.
* Per-group entry counts are small; the cost is milliseconds (to be
  verified by benchmark).

**Trade-offs:**

* Repeated calculation on every request; slower at very large entry
  counts.

**Future path:**

* Periodic balance snapshots plus calculation only from newer
  entries, verifiable against the ledger.


### Decision 2: Backend framework is FastAPI

**Options considered:**

* Django: rejected, it bundles authentication, database access and
  validation, which hides the concepts this project is meant to
  demonstrate.
* Flask: rejected, validation and error handling would have to be
  written by hand.
* Express (Node.js): rejected, adds a new language and async model
  without any benefit for this project's goals.
* Spring Boot (Java): rejected for the same reason.
* FastAPI: chosen.

**Why I chose this:**

* Python is already familiar, so effort goes into engineering
  concepts rather than syntax.
* Requires declaring the shape of incoming data, which makes input
  validation an explicit, visible part of the code.
* Auto-generated API documentation makes endpoints easy to test
  and demonstrate.
* Python's standard library includes a heap (heapq), which the
  debt-simplification algorithm needs.

**Trade-offs:**

* Database access and authentication must be assembled manually,
  which takes more effort but gives deeper understanding.

**Future path:**

* If a different stack is needed, the concepts (REST, validation,
  authentication, transactions) transfer directly.


### Decision 3: Database is PostgreSQL

**Options considered:**

* MySQL: rejected, free managed hosting options were limited.
* SQLite: rejected, a file-based database stored on the app server
  can be lost when the host restarts the app, and it handles
  simultaneous writes poorly.
* MongoDB: rejected, the data is strongly relational (users, groups,
  expenses, settlements) and money requires enforced relationships
  and ACID transactions.
* PostgreSQL: chosen.

**Why I chose this:**

* Relational model with enforced foreign keys and constraints suits
  connected financial data.
* Full ACID transaction support, needed so ledger writes either
  all succeed or all fail.
* Structure changes run inside transactions, so a failed change
  does not leave tables half-modified.
* Free managed hosting is available for deployment.

**Trade-offs:**

* Slight syntax differences from MySQL require adjustment.

**Future path:**

* Add indexes based on measured query plans (EXPLAIN ANALYZE) as
  data volume grows.


### Decision 4: Frontend is React

**Options considered:**

* Plain HTML, CSS and JavaScript: rejected, manual page updates
  become hard to keep consistent as the number of changing screens
  grows.
* Server-rendered pages (Jinja2 templates): rejected, couples the
  interface to the backend and removes the clean API boundary.
* Next.js: rejected, adds a second server layer on top of the
  FastAPI backend.
* React with Vite: chosen.

**Why I chose this:**

* Component-based structure suits repeated interface pieces such as
  expense rows, balance cards and group cards.
* State-driven rendering keeps the screen consistent when balances
  change after an expense or settlement.
* The frontend only calls the REST API and displays results, so the
  backend stays independent of the interface.

**Trade-offs:**

* Extra build tooling and more code than plain JavaScript for
  simple pages.

**Future path:**

* Typed code (TypeScript) could be added for safer refactoring as
  the interface grows.


### Decision 5: Passwords are hashed with Argon2

**Options considered:**

* Plain text: rejected, a database leak would expose every password.
* Reversible encryption: rejected, a leaked key exposes every
  password.
* Fast hashes (MD5, SHA-256): rejected, designed for speed, which
  makes brute-force guessing cheap.
* bcrypt: considered, remains a valid fallback.
* Argon2: chosen.

**Why I chose this:**

* Memory-hard: each hash requires a configurable amount of RAM,
  which makes large-scale GPU brute-force attacks expensive.
* Includes a random salt per password.
* Not limited to 72 bytes, unlike bcrypt, which silently truncates
  longer passwords.

**Trade-offs:**

* Each hash uses memory, so many simultaneous logins can strain a
  low-memory host; parameters must be tuned to the environment.

**Future path:**

* Switch to bcrypt if memory limits make Argon2 impractical, and
  upgrade stored hashes at the next login.


### Decision 6: Authentication uses short-lived JWTs

**Options considered:**

* Server-side sessions: rejected, the server must store and look up
  every session, and the cookie handling is harder when the
  frontend and API are hosted separately.
* OAuth login with an external provider: rejected, it hides the
  authentication mechanics and adds an external dependency.
* JWT: chosen.

**Why I chose this:**

* Stateless: the server verifies a signature and keeps no session
  records.
* Works naturally with a separately hosted frontend and API.
* The token holds only a user ID and an expiry time.

**Trade-offs:**

* A token cannot be revoked before it expires, so expiry is kept
  short.
* The signing secret must be kept private, since anyone with it
  could forge tokens.
* The payload is readable by anyone holding the token, so it
  contains nothing sensitive.

**Future path:**

* Refresh tokens and a token blocklist for earlier revocation.



# Architecture Decision Log (LLD)

## Database Decision

### Decision 7: Expenses and shares reference membership by a two-column key

**Options considered:**

* Expenses and shares reference only a membership id: rejected, the
  database checks the member exists but not that they belong to the
  same group as the expense, so a share could point to a member of
  another group.
* Group and member checked only in application code: rejected, a bug
  in any code path could store inconsistent data.
* Expenses and shares store the group id and reference the pair
  (membership id, group id) on the membership table: chosen.

**Why I chose this:**

* The database rejects any expense or share whose member does not
  belong to the stated group, protecting the payer and every
  participant.
* Financial data needs the strongest integrity the database can give.
* Membership rows are never deleted. Leaving a group sets a left_at
  timestamp, so ledger history stays intact.

**Trade-offs:**

* The group id is stored in more than one table, and foreign keys
  span two columns, which makes the schema more intricate.
* The database cannot check that a member is currently active or that
  shares add up to the expense amount, so those rules stay in
  application code with tests.
* Membership rows accumulate over time, since they are never removed.

**Future path:**

* Keep a full history of every leave and rejoin instead of only the
  latest left_at value.


### Decision 8: Group membership starts as an invitation

**Options considered:**

* Any member can add anyone directly: rejected, a person could be
  added and charged without ever agreeing to join.
* Only the group creator can add people: rejected, it limits who can
  add but still gives the added person no say.
* Added people start as invited and must accept: chosen.

**Why I chose this:**

* Expenses can include only members who accepted, so nobody can owe
  money in a group they did not agree to join.
* Needs no email service. The invited person sees the invitation in
  the app.

**Trade-offs:**

* Adds a membership state (invited, active, left) and an accept
  action to build and test.
* Invitations only appear when the person next opens the app.

**Future path:**

* Email or link-based invitations.


### Decision 9: Payments are recorded by the receiver

**Options considered:**

* Payer records the payment: rejected, a false claim of payment would
  harm the receiver.
* Payer reports and receiver confirms: rejected for now, adds a
  pending state and a second action.
* Receiver records the payment: chosen.

**Why I chose this:**

* A false record can only harm the person who made it, since it
  erases a debt owed to them, so it cannot be used against someone
  else.
* One action creates one ledger row, with no intermediate state.
* Settlements are new ledger rows, so expenses and shares are never
  changed.

**Trade-offs:**

* The payer cannot record a payment themselves, so they depend on
  the receiver to confirm it.

**Future path:**

* A two-step flow where the payer reports and the receiver confirms.


### Decision 10: Money is stored as integers in paise

**Options considered:**

* Floating-point numbers: rejected, they cannot represent many
  decimals exactly, so rounding errors accumulate and balances stop
  adding up to zero.
* Exact decimal type: rejected, values still travel through code and
  JSON as decimals, where float mistakes can creep back in.
* Integers in paise: chosen.

**Why I chose this:**

* All arithmetic is exact whole-number arithmetic.
* A split that does not divide evenly leaves an explicit remainder,
  so shares can always be made to add up exactly to the total.
* Rupees are only shown when displaying values.

**Trade-offs:**

* Every amount in the API is in paise, so inputs and outputs need
  converting for display.

**Future path:**

* Add a currency column if more than one currency is needed.


### Decision 11: Mistakes are corrected with reversal entries

**Options considered:**

* A table of cancelled expenses that calculations must skip:
  rejected, forgetting the exclusion anywhere would silently produce
  wrong balances.
* Editing an expense and keeping a history table: rejected, it
  contradicts the immutable ledger.
* Reversal entries with negative amounts: chosen.

**Why I chose this:**

* The balance rule stays "add up every row," with no special case.
* A reversal is a new expense with negated amounts and shares, linked
  to the original, so the history stays complete.
* The link is unique, so an expense cannot be reversed twice, and a
  composite key keeps the reversal in the same group.
* A correction is a reversal plus a new expense saved in one
  transaction.

**Trade-offs:**

* The amount check becomes a sign rule: positive for normal
  expenses, negative for reversals.
* Code must ensure a reversal exactly negates the original and its
  shares.

**Future path:**

* Show an expense and its reversal together as "cancelled" in the
  interface.



## Algorithm Decision

### Decision 12: Debt simplification uses greedy matching with two heaps

**Options considered:**

* Exact minimum number of payments through backtracking or dynamic
  programming: rejected as the default, the problem is NP-hard and
  the running time grows exponentially with group size.
* Greedy matching with two heaps: chosen.

**Why I chose this:**

* Guarantees at most N - 1 payments, since every payment settles at
  least one member.
* O(R) to compute balances, then O(N log N) to match.
* Deterministic: ties are broken by member id, so the same ledger
  always gives the same plan.

**Trade-offs:**

* Not guaranteed to be the minimum number of payments.

**Future path:**

* An exact solver for small groups, with a fall back to greedy, and
  a benchmark comparing the two.



## Class (Strategy) Decision

### Decision 13: Split rules are implemented with the Strategy pattern

**Options considered:**

* One function with an if/else chain on the split type: rejected,
  every new rule would require editing code that already works.
* Strategy pattern: chosen.

**Why I chose this:**

* Each rule (equal, exact, later percentage) is its own class
  implementing a shared abstract method, so a new rule is added
  without modifying existing ones.
* Each rule can be unit tested in isolation.
* Shares are computed once when the expense is created and then
  stored, so changing a rule later never alters existing ledger
  entries.

**Trade-offs:**

* More classes and files than an if/else chain for only two rules.

**Future path:**

* Add percentage and share-based splits as new strategy classes.


### Decision 14: Equal-split remainder goes to the lowest member ids

**Options considered:**

* The payer takes the remainder: rejected, the payer may not be a
  participant, which creates a special case.
* Random assignment: rejected, results would not be reproducible and
  tests could not rely on them.
* Rotate by expense id: rejected for now, more complex to explain
  and test.
* Lowest member ids get one extra paisa each: chosen.

**Why I chose this:**

* Deterministic: the same input always produces the same shares,
  which tests and a split preview both depend on.
* Shares always sum exactly to the total, since all arithmetic uses
  integer paise.

**Trade-offs:**

* Members with lower ids receive a few extra paise more often.

**Future path:**

* Rotate the remainder fairly across expenses.


### Decision 15: The backend is organized into layers

**Options considered:**

* All logic inside route functions: rejected, tangled and hard to
  test.
* Many extra layers (repositories, domain objects): rejected, more
  structure than this project needs.
* Routes, schemas, services, models and a pure algorithm module:
  chosen.

**Why I chose this:**

* Each layer has one job and can be tested on its own.
* The algorithm is plain functions with no database or web code, so
  it can be tested with plain numbers.

**Trade-offs:**

* More files than a single-module design.

**Future path:**

* Add a repository layer if data access grows more complex.



## API Decision

### Decision 16: The payer is always the logged-in user

**Options considered:**

* Any member can record an expense paid by another member: rejected,
  a wrong entry in someone else's name stays unnoticed until that
  person logs in, and payments may already have happened.
* The payer is always the logged-in user: chosen.

**Why I chose this:**

* Nobody can credit or charge another member without that person's
  own action.
* Identity comes only from the login token, so there is no payer
  field in the request that could be forged.
* No extra audit column is needed, since the creator is the payer.

**Trade-offs:**

* Less convenient: the person who actually paid must enter the
  expense themselves.


### Decision 17: Expenses can be reversed after payments were recorded

**Options considered:**

* Block reversal once payments exist: rejected, it would trap users
  with wrong expenses, since mistakes are often noticed late.
* Allow it with no feedback: rejected, users could be surprised by
  the new balances.
* Allow it, with a warning in the interface: chosen.

**Why I chose this:**

* Settlements are independent ledger rows recording real money, not
  tied to any single expense. Reversing an expense cancels only the
  expense, and balances recalculate correctly, with an overpayment
  becoming a new debt.
* No special-case logic is needed in the ledger or the algorithm.

**Trade-offs:**

* The warning is shown by the interface, so the server does not
  enforce it.


### Decision 18: Reversal is blocked while a participant is not active

**Options considered:**

* Allow it: rejected, a member who has left would hold a balance
  that nobody can settle, since only active members can record
  payments.
* Block it while any participant is not an active member: chosen.

**Why I chose this:**

* Keeps the rule "a member can leave only at zero balance" true.
* One simple rule: reversal becomes possible again once the person
  rejoins and accepts.

**Trade-offs:**

* An expense involving a former member cannot be corrected until
  they return.
  

### Decision 19: The API never uses PUT, PATCH or DELETE

**Options considered:**

* PATCH on membership fields: rejected, awkward when a change comes
  with business rules.
* DELETE for leaving a group: rejected, membership rows are never
  deleted.
* POST for creations and actions (accepting, leaving, reversing):
  chosen.

**Why I chose this:**

* The ledger is append-only, so a correction is a created reversal
  and returns 201.
* Changes that carry rules are modelled as actions with clear
  names.

**Trade-offs:**

* Action URLs such as accept and leave contain verbs, a small
  departure from strict REST.



# Architecture Decision Log (Implementation)

## Data Access and Migration Decision

### Decision 20: Database access uses the SQLAlchemy ORM

**Options considered:**

* Raw SQL with the psycopg driver: rejected, every query and every
  row-to-object conversion has to be written by hand, and one query
  built without parameters can open an SQL injection hole.
* Hybrid of ORM and raw SQL: rejected, two query styles in one
  codebase add inconsistency without a current need.
* SQLAlchemy ORM (on top of psycopg): chosen.

**Why I chose this:**

* Development is faster because the ORM removes repetitive query and
  conversion code.
* Tables map directly to Python classes, so I don't convert rows into
  objects by hand.
* Queries built with the ORM are parameterized automatically, which
  protects against SQL injection.
* A session groups related writes into one transaction, so an expense
  and its shares are saved together or not at all.

**Trade-offs:**

* The SQL is generated and hidden from the code, so inefficient
  queries are easy to miss and need to be checked in the logs.
* Loading related data lazily can run one extra query per row (the
  N+1 problem), so relationship loading has to be chosen deliberately.

**Future path:**

* Use raw SQL for a specific query if measurement shows the generated
  one is too slow.


### Decision 21: Table structure is managed with Alembic migrations

**Options considered:**

* SQLAlchemy create_all: rejected, it creates missing tables but
  cannot change existing ones.
* Hand-written ALTER TABLE: rejected, every change must be repeated
  on each database and is easy to forget.
* Alembic: chosen.

**Why I chose this:**

* Changes the structure without losing existing data.
* Each change is a file in Git, so local and deployed databases get
  the same steps.

**Trade-offs:**

* Extra setup, and generated migrations must be reviewed.


## Security Library Decision

### Decision 22: argon2-cffi for password hashing

**Options considered:**

* passlib: rejected, no longer actively maintained.
* argon2-cffi: chosen.

**Why I chose this:**

* Does one job, with simple hash and verify methods.

**Trade-offs:**

* Changing algorithms later means changing code. pwdlib could be
  revisited then.

### Decision 23: PyJWT for tokens

**Options considered:**

* python-jose: rejected, its extra features are not needed.
* PyJWT: chosen.

**Why I chose this:**

* Small and focused on signing and verifying JWTs, which is all I need.

**Trade-offs:**

* No support for encrypted tokens, which this project does not need.


## Testing Decision

### Decision 24: pytest for automated tests

**Options considered:**

* unittest: rejected, it needs more boilerplate.
* pytest: chosen.

**Why I chose this:**

* Tests are plain functions using plain assert statements.

**Trade-offs:**

* One more package to install.


## Error Handling Decision

### Decision 25: Duplicate registrations are detected after the insert fails

**Options considered:**

* Check before inserting only: rejected, two simultaneous requests
  can both pass the check.
* Check before inserting and also catch the database error: rejected,
  it adds two lookups to every successful registration.
* Insert, and report only the broken constraint: rejected, the user
  learns about one taken field at a time.
* Insert, and if rejected, look up which fields are taken: chosen.

**Why I chose this:**

* The unique constraints keep it safe under simultaneous requests.
* The user sees every taken field at once.
* A successful registration runs no extra lookups.

**Trade-offs:**

* A failed registration costs a rollback and two more queries.


## Frontend Decisions

### Decision 26: The token is kept in an HttpOnly cookie

**Options considered:**

* In memory (React state): rejected, lost on every refresh.
* localStorage: rejected, any script on the page can read the token.
* HttpOnly cookie with SameSite=Lax: chosen.

**Why I chose this:**

* This is a financial ledger, and page scripts cannot read the token.
* It survives a refresh.
* The frontend reaches the API through a proxy on the same site.

**Trade-offs:**

* Cookies are sent automatically, so CSRF must be considered.
  SameSite=Lax reduces it, and GET requests must never change data.
* Needs a logout endpoint and proxy setup.
* XSS can still send requests while the page is open.

### Decision 27: Styling uses Tailwind CSS

**Options considered:**

* Plain CSS: rejected, needs class names and a separate stylesheet.
* Tailwind: chosen.

**Why I chose this:**

* I know CSS, and styles stay next to the markup.

**Trade-offs:**

* Extra setup, and long class lists in components.

### Decision 28: Service errors are mapped to HTTP replies centrally

**Options considered:**

* try/except in each route: rejected, the same mapping is repeated
  across many routes.
* Central exception handlers: chosen.

**Why I chose this:**

* One place to change a status code, and routes stay short.

**Trade-offs:**

* The status code is not visible in the route itself.

### Decision 29: React Router for moving between screens

**Options considered:**

* Keep the current screen in React state: rejected, a refresh returns
  to the group list and the Back button does not.
* React Router: chosen.

**Why I chose this:**

* Each screen has its own address, so refresh and Back work.

**Trade-offs:**

* One more library to install.



## Class Design Decision

### Decision 30: Each split class receives its own data when created

**Options considered:**

* One method with optional arguments for every rule: rejected, it
  grows with each rule and most classes ignore most arguments.
* Data passed to each class when it is created: chosen.

**Why I chose this:**

* The call calculate_shares(amount) is the same for every rule.
* Adding a rule does not change the other classes.

**Trade-offs:**

* Each class needs its own constructor.



## Concurrency and Data Decisions

### Decision 31: The group row is locked for ledger writes

**Options considered:**

* No locking: rejected, two requests could both pass a balance check.
* Serializable transactions: rejected, needs retry logic.
* SELECT ... FOR UPDATE on the group row: chosen.

**Trade-offs:**

* Writes within one group happen one at a time.

### Decision 32: Email is removed from registration

**Why I chose this:**

* Nothing used it.
* Without verification, someone could register another person's email
  and block the real owner.

**Trade-offs:**

* No way to contact users or recover a password.
* Replaces the email lookup described in Decision 25.