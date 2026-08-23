# ETAPA 6.12.2 — Change Manifest

## Added

- OAuth transport contracts and sanitized errors;
- PKCE state/verifier/challenge utilities;
- simulated in-memory OAuth transport;
- OAuth session repository;
- OAuth lifecycle service;
- OAuth request schemas;
- six feature-flagged OAuth API routes;
- 24 OAuth lifecycle tests;
- security, compatibility, test and application documentation.

## Updated

- API version from `0.1.6` to `0.1.7`;
- sprint marker from `220.1.6` to `220.1.7`;
- marketplace connector repository to preserve explicit null scheduling and
  query API accounts by external identity;
- marketplace connector service to block premature Mercado Livre API account
  activation while live flags are disabled;
- marketplace connector API to report that activation block as HTTP 409;
- `.env.example` with disabled simulated-transport configuration;
- README with the 6.12.2 status and boundaries.

## Unchanged

- migration head: `0006_marketplace_oauth`;
- public table count: 16;
- Docker Compose;
- real `.env`;
- connector worker configuration;
- marketplace sync implementation;
- publication and performance ingestion logic.
