# ETAPA 6.12.2 — Test Report

## Environment

- Python: local container environment compatible with Python 3.12 project code
- database for automated tests: isolated SQLite files
- migration path exercised: baseline through `0006_marketplace_oauth`
- network: simulated OAuth flow includes a test that fails on socket creation

## Focused OAuth suite

```text
Ran 24 tests
OK
```

Coverage includes:

- state hash persistence;
- redirect allowlist rejection;
- unique state and PKCE challenge;
- callback success;
- disabled API account creation;
- response and settings redaction;
- invalid state;
- callback replay;
- expired session;
- invalid code;
- PKCE mismatch;
- safe status;
- versioned refresh;
- stale refresh version;
- invalid refresh and reauthorization;
- ambiguous refresh without rotation;
- disconnect and soft delete;
- session cancellation;
- account reuse on reauthorization;
- identity mismatch;
- live-flag enable block;
- feature-flag guard;
- explicit null `next_sync_at` persistence;
- no socket calls;
- audit records preserved without destructive deletion.

## Full regression suite

```text
Ran 70 tests in 8.931s
OK
```

The exact duration is environment-dependent. The load-bearing result is 70
passing tests with exit code zero.

## OpenAPI inspection

```text
version: 0.1.7
paths: 77
operations: 85
OAuth paths: 6
```

## Result

Prepared package passes focused tests, full regression, Python compilation and
OpenAPI inspection. It has not been applied to the user's active project.
