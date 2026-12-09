# 0002: Money as integer cents, split with the largest remainder method

Status: Accepted (2026-12-08)

## Context

The app's main promise is that per-person totals add up to the receipt total to the cent. Floats cannot represent most decimal amounts exactly (0.1 + 0.2 != 0.3), and naive rounding of shares loses or invents cents.

## Options

1. Floats, rounded for display.
2. `Decimal` amounts with rounding rules.
3. Integer cents everywhere, with the largest remainder method for splitting.

## Decision

Option 3. Amounts are `int` in Python, `BIGINT` in SQL and integers in JSON. An item or charge is split by giving everyone the rounded-down share and handing out the leftover cents to the largest fractional parts, with ties broken by the order the organizer added people. Tax and tip are split in proportion to each person's item subtotal with the same method.

## Consequences

- Shares always sum exactly to the amount being split, so the totals invariant can be checked and enforced.
- Ties are broken deterministically, so the same bill always gives the same split.
- The frontend converts cents to display strings only for display.
- Property-based tests (Hypothesis) can check the invariants on thousands of random bills.
