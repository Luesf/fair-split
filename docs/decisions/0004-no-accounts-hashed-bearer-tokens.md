# 0004: No accounts: three hashed bearer tokens and an organizer-made list of people

Status: Accepted (2026-12-08)

## Context

People at a restaurant table won't sign up for an account to split a bill. The app still has to stop one person from claiming items for another, and stop guests from editing the bill.

## Options

1. User accounts with login.
2. One shared link that allows everything.
3. Capability tokens: a share token to read, a participant token per person, and an admin token for the organizer.

## Decision

Option 3. Each token is 128 random bits, stored only as a hash, sent as `Authorization: Bearer`, and never logged. The organizer creates the list of people; each friend picks their name once, which issues their participant token. The organizer can release a name so it can be picked again.

## Consequences

- No sign-up and no personal data beyond display names.
- A stolen database doesn't reveal usable tokens, because only hashes are stored.
- Anyone with the link could pick a free name that isn't theirs. That is accepted for an app used among friends, and the organizer can fix it.
- Losing the admin token means losing admin access to that bill. That is acceptable because bills are short-lived (30 days).
