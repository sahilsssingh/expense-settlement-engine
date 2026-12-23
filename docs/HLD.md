# High-Level Design

## Overview
A web application where groups record shared expenses in an
immutable ledger and receive a simplified list of payments (at most N - 1 for N people) that settles all balances

## Components

Browser (React) --> API Server (FastAPI) --> Database (PostgreSQL)
                     |
                     +-- Debt simplification algorithm
                         (runs inside the server)


| Component | Responsibility |
|---|---|
| React frontend | Collects input, sends requests, displays results. Holds no business rules and no permanent data. |
| FastAPI backend | Validates input, authenticates users, checks permissions, applies business rules, runs the debt simplification algorithm, reads and writes the database. |
| PostgreSQL | Permanent storage for users, groups, ledger entries and settlements, with enforced relationships and ACID transactions. |

## Key design principles
* The ledger is append-only. Mistakes are corrected with new entries,
  never edits or deletes, so there is always an audit trail.
* Balances and the settlement plan are derived from the ledger on
  every request and never stored, so they cannot become stale.
* Money is stored as integers in the smallest currency unit.
* The browser is untrusted. All validation and permission checks
  happen on the server.
* Membership rows are never deleted. Leaving a group sets a
  timestamp, so ledger history stays intact.
* Payments are ledger rows recorded by the receiver. They are not
  tied to any single expense.

## Request flow: recording a payment
1. The receiver taps "I received" in the React app and chooses who
   paid them and the amount.
2. The browser sends a request to the API with the user's JWT.
3. The server verifies the token (authentication).
4. The server checks the user and the payer are active members of
   the group, and that the amount is positive and does not exceed
   what is owed (authorization and validation).
5. The server records a new settlement entry in the database inside
   a transaction.
6. The server responds, and the interface refreshes the user's view.

## Authentication
Passwords are hashed with Argon2. After login, the server issues a
short-lived JWT containing only the user ID and expiry. The server
keeps no session records.

## Out of scope for version 1
Email invitations, notifications, proof photo uploads, animated
graph visualization, AI receipt parsing, real-time updates.

## Detailed design
See the LLD for the schema, algorithm, class design and API.

## Decisions
See the Architecture Decision Log (decisions 1 to 6).