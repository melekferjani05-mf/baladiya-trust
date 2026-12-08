# Collective Integration - Final Test Results

Date: 2026-12-08

## Final automated tests under Docker

| Test suite | Passed | Failed |
|---|---:|---:|
| Main pytest suite | 146 | 0 |
| Django test suite | 52 | 0 |
| TOTAL | 198 | 0 |

Both test suites completed successfully under Docker.
The total represents cumulative test executions.

## Docker runtime validation

- All 10 configured services started successfully.
- 8 long-running services operational.
- 2 initialization services completed with exit code 0.
- PostgreSQL and Django health checks passed.
- Smart contract deployment completed successfully.
- Streamlit dashboard accessible with GraphQL-backed data.
- Live SSE connection established.
- Both n8n notification branches executed successfully.
- SMTP nodes completed successfully.
- PostgreSQL integration test enabled under Docker.

## Previous automated test results (historical)

| Test suite | Passed | Failed |
|---|---:|---:|
| Main pytest suite | 142 | 0 |
| PostgreSQL persistence integration | 1 | 0 |
| Django REST, JWT and permissions | 22 | 0 |
| Blockchain receipt validation | 6 | 0 |
| GraphQL | 6 | 0 |
| SSE | 6 | 0 |
| gRPC telemetry persistence | 4 | 0 |
| n8n notification client | 8 | 0 |
| TOTAL | 195 | 0 |

The PostgreSQL test was initially skipped because it
requires explicit activation. It was subsequently
executed successfully.

## Additional integration validations

- Real PostgreSQL checkpoint restoration.
- Django-backed GraphQL queries.
- JWT authentication and regional auditor scope.
- Live gRPC telemetry persistence.
- Real-time SSE dashboard updates.
- Human-in-the-loop agent approval.
- Local Anvil blockchain settlement.
- Blockchain receipt persistence in Django.
- Authenticated n8n webhook.
- HTTP 403 for unauthenticated webhook requests.
- Automatic critical anomaly notifications.
- Automatic blockchain webhook notifications.
- SMTP email delivery tests.
- Persistent notification tracking.
- Demo database initialization without duplicates.

## Docker preparation

- 10 configured services.
- 4 persistent volumes.
- 13 required files verified.
- YAML syntax validated.
- Service dependencies checked.
- Automatic database migrations.
- Automatic LangGraph checkpoint initialization.
- Reproducible demonstration data.
- Automatic Solidity deployment configured.

## Known limitations

- Final Docker runtime validation completed locally.
- Email receipt in the destination inbox remains to be confirmed.
- Notification worker may terminate when n8n rejects an event.
- Redis is declared but not actively used by Django.
- Blockchain anchoring uses a local Anvil test network.
- Cryptographic commitments are not full ZK proofs.
- No real financial transfers are performed.
- Exactly-once email delivery is not guaranteed.
- Dependency deprecation warnings remain non-blocking.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
