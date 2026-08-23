# Aplicação segura — ETAPA 6.12.2

This document describes the later application checkpoint. The preparation
package itself does not apply changes.

## Preconditions

- ETAPA 6.12.1 is homologated;
- post-6.12.1 PostgreSQL backup is confirmed and validated;
- API is 0.1.6;
- migration is `0006_marketplace_oauth`;
- PostgreSQL has 16 public tables;
- connector worker is stopped;
- package size, SHA-256 and internal manifest are validated.

## Safe application sequence

1. Extract to a unique staging directory.
2. Verify every staged file against the internal manifest.
3. Create a candidate backend copy.
4. Apply the overlay only to the candidate copy.
5. Build a candidate Docker image.
6. Run Python compilation.
7. Run the focused OAuth suite.
8. Run all 70 tests with network disabled where applicable.
9. Back up every active file that will be replaced.
10. Preserve the previous backend image under a unique tag.
11. Copy only manifest-listed files.
12. Recreate only the backend service.
13. Confirm API 0.1.7, 77 paths and 85 operations.
14. Confirm migration remains 0006 and tables remain 16.
15. Confirm all pre-existing row counts remain unchanged.
16. Confirm OAuth tables and secret records are unchanged by application.
17. Confirm `.env`, Docker Compose and all dumps are unchanged.
18. Run all 70 tests in the active backend.
19. Confirm connector worker remains stopped.
20. Write an application report.

## Prohibited

- real credentials;
- enabling OAuth or live HTTP flags;
- starting connector worker;
- migration creation or execution beyond existing startup verification;
- external marketplace traffic;
- deleting backups or data;
- `docker compose down -v`;
- volume prune/removal;
- SQL `DROP`, `TRUNCATE` or `DELETE`.
