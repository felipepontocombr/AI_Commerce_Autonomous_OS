# ETAPA 6.12.2 — OAuth Lifecycle

## Status

Prepared and tested locally. Not applied to the active project by this package.

## Scope

This stage implements a server-side OAuth lifecycle foundation for Mercado
Livre with an injected, in-memory simulated transport only. It adds:

- one-time random state with SHA-256 persistence;
- exact redirect URI allowlist validation;
- PKCE S256 verifier/challenge generation;
- encrypted temporary authorization context through `secret://`;
- authorization-code exchange through a simulated transport;
- encrypted token-bundle persistence;
- API connector account creation in `DISABLED` state;
- `sync_enabled=false` and `next_sync_at=null` after authorization;
- safe OAuth status metadata;
- versioned refresh-token rotation;
- stale-version rejection;
- explicit reauthorization and uncertain-refresh states;
- token revocation simulation and soft-delete disconnect;
- session cancellation and expiry without destructive SQL;
- six FastAPI routes protected by disabled-by-default feature flags.

## Runtime target

- API: `0.1.7`
- sprint: `220.1.7`
- migration: remains `0006_marketplace_oauth`
- public PostgreSQL tables: remain 16
- OpenAPI paths: 77
- OpenAPI operations: 85
- automated tests: 70

## Routes

```text
POST /marketplace-oauth/mercado-livre/start
GET  /marketplace-oauth/mercado-livre/callback
GET  /marketplace-oauth/accounts/{account_id}/status
POST /marketplace-oauth/accounts/{account_id}/refresh
POST /marketplace-oauth/accounts/{account_id}/disconnect
POST /marketplace-oauth/sessions/{oauth_session_id}/cancel
```

## Feature flags

```text
MERCADO_LIVRE_OAUTH_ENABLED=false
MERCADO_LIVRE_OAUTH_TRANSPORT=disabled
MERCADO_LIVRE_OAUTH_REDIRECT_URIS_JSON=[]
```

The API layer refuses the routes unless OAuth is explicitly enabled and the
transport is exactly `simulated`. There is no live HTTP transport in this
stage.

## Persistence

No new migration is included. The implementation reuses:

- `marketplace_oauth_sessions`;
- `runtime_secret_records`;
- `marketplace_connector_accounts`.

The raw state, PKCE verifier, access token and refresh token are never stored in
plaintext. The account stores only a `secret://` credential reference and safe
metadata.

## Account safety

A successful simulated callback creates or reuses a Mercado Livre API account
with:

```text
status = DISABLED
sync_enabled = false
next_sync_at = null
```

The existing enable operation also refuses to activate a Mercado Livre API
account while the live-connector and Mercado Livre sync flags are off.

## Excluded

- real credentials;
- external HTTP calls;
- real token exchange or refresh;
- live marketplace sync;
- publication;
- visits;
- orders or sales;
- webhooks;
- worker activation;
- other marketplaces.
