# ETAPA 6.12.2 — Security Review

## Result

Approved for a simulated-only implementation package. This review does not
authorize real OAuth credentials or external HTTP traffic.

## Controls implemented

### State and callback

- state is generated with a cryptographically secure random source;
- only SHA-256 of state is persisted;
- state is unique through an existing database index;
- a session is accepted only while `PENDING`;
- used, cancelled, failed and expired sessions are rejected;
- callback replay is rejected;
- expiry changes the session to `EXPIRED`;
- exact redirect URI allowlist matching is mandatory;
- redirect URI hash is persisted in the OAuth session.

### PKCE

- verifier length is constrained to the PKCE range;
- challenge uses SHA-256 and base64url without padding;
- method is `S256`;
- verifier is stored only inside an encrypted secret bundle;
- verifier is never returned by the API;
- temporary PKCE context is soft-deleted after use, failure, cancellation or
  expiration.

### Tokens

- token bundle is stored through AES-GCM runtime secret storage;
- account stores only a `secret://` reference;
- public responses exclude credential reference, access token, refresh token,
  ciphertext and nonce;
- refresh requires an expected secret version;
- stale versions are rejected;
- successful refresh rotates both token values and ciphertext;
- invalid refresh marks reauthorization required;
- ambiguous refresh is not retried and marks an uncertain state;
- disconnect revokes through the simulated transport and soft-deletes the
  token secret.

### Runtime isolation

- simulated transport performs no socket calls;
- feature flags default to disabled;
- no real HTTP client exists in the package;
- no real credential is included;
- API accounts remain disabled;
- connector worker remains outside scope and must remain stopped;
- no migration or destructive SQL is included.

## Residual risks

- API authentication and tenant isolation are not yet implemented. OAuth routes
  must not be exposed publicly in the current system.
- The simulated transport is not a production Mercado Livre client.
- Secret keys still depend on secure external environment configuration.
- A real refresh flow will require provider-specific timeout and response
  handling in a later separately approved stage.
