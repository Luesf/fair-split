# 0007: TypeScript 6.0 with ESLint, not TypeScript 7 with oxlint

Status: Accepted (2026-12-08)

## Context

The project requires strict TypeScript with no `any`, enforced by ESLint (CLAUDE.md). The Vite React template (create-vite 9) now ships TypeScript 7, the Go-based compiler, and replaces ESLint with oxlint. typescript-eslint, which provides the type-aware rules that ban `any` and unsafe use of untyped values, supports only TypeScript below 6.1 (checked with typescript-eslint 8.75.0).

## Options

1. TypeScript 7 with oxlint and its type-aware add-on: faster, but newer and less proven, and it changes the stack in CLAUDE.md.
2. TypeScript 6.0, the last JavaScript-based release, with ESLint and typescript-eslint `strictTypeChecked`.

## Decision

Option 2. TypeScript is pinned to 6.0.3, and ESLint uses typescript-eslint's `strictTypeChecked` and `stylisticTypeChecked` configs plus `eslint-config-prettier`.

## Consequences

- The stack stays as documented, and ESLint is the widely known standard.
- Type checking is slower than with TypeScript 7. That doesn't matter at this project's size.
- Revisit when typescript-eslint supports TypeScript 7: upgrade both together, and record the change in a new ADR that supersedes this one.
