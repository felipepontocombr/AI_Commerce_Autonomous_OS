# Contrato atual da API

- Título: `AI Commerce Autonomous OS`
- Versão: `0.1.5`
- Caminhos OpenAPI: `71`
- Operações HTTP: `79`

O snapshot completo está em `continuity/OPENAPI_SNAPSHOT.json`.

| Método | Caminho | Operação | Tags |
|---|---|---|---|
| `GET` | `/` | Home |  |
| `GET` | `/agents` | List Agents |  |
| `GET` | `/agents/brain` | List Agents |  |
| `POST` | `/agents/execute` | Execute Agent |  |
| `GET` | `/agents/history` | Agent History |  |
| `GET` | `/catalog` | Catalog |  |
| `POST` | `/catalog/import` | Import Product |  |
| `GET` | `/collaboration` | History |  |
| `POST` | `/collaboration` | Collaborate |  |
| `GET` | `/compliance` | History |  |
| `POST` | `/compliance/check` | Validate |  |
| `GET` | `/creative-memory/history` | History | Creative Memory |
| `GET` | `/creative-memory/learning` | Learning | Creative Memory |
| `POST` | `/creative-memory/performance` | Register Performance | Creative Memory |
| `GET` | `/creative-memory/recommendation/{sku}` | Recommendation | Creative Memory |
| `GET` | `/decision` | List Decisions |  |
| `POST` | `/decision` | Make Decision |  |
| `GET` | `/decision-loop/history` | History |  |
| `POST` | `/decision-loop/learning` | Learning |  |
| `POST` | `/decision-loop/run` | Run |  |
| `POST` | `/decision-loop/strategy` | Strategy |  |
| `GET` | `/knowledge` | List Knowledge |  |
| `POST` | `/knowledge` | Create Knowledge |  |
| `GET` | `/learning/analyze` | Analyze | Learning |
| `GET` | `/learning/history` | History | Learning |
| `GET` | `/listing` | Listings |  |
| `POST` | `/listing/generate` | Create Listing |  |
| `GET` | `/marketplace-connectors/accounts` | List Accounts | Marketplace Connectors |
| `POST` | `/marketplace-connectors/accounts` | Create Account | Marketplace Connectors |
| `GET` | `/marketplace-connectors/accounts/{account_id}` | Get Account | Marketplace Connectors |
| `PUT` | `/marketplace-connectors/accounts/{account_id}` | Update Account | Marketplace Connectors |
| `GET` | `/marketplace-connectors/accounts/{account_id}/cursor` | Account Cursor | Marketplace Connectors |
| `POST` | `/marketplace-connectors/accounts/{account_id}/disable` | Disable Account | Marketplace Connectors |
| `POST` | `/marketplace-connectors/accounts/{account_id}/enable` | Enable Account | Marketplace Connectors |
| `POST` | `/marketplace-connectors/accounts/{account_id}/sync` | Sync Account | Marketplace Connectors |
| `GET` | `/marketplace-connectors/dead-letters` | List Dead Letters | Marketplace Connectors |
| `POST` | `/marketplace-connectors/dead-letters/retry-due` | Retry Due Dead Letters | Marketplace Connectors |
| `GET` | `/marketplace-connectors/dead-letters/{dead_letter_id}` | Get Dead Letter | Marketplace Connectors |
| `POST` | `/marketplace-connectors/dead-letters/{dead_letter_id}/ignore` | Ignore Dead Letter | Marketplace Connectors |
| `POST` | `/marketplace-connectors/dead-letters/{dead_letter_id}/resolve` | Resolve Dead Letter | Marketplace Connectors |
| `POST` | `/marketplace-connectors/dead-letters/{dead_letter_id}/retry` | Retry Dead Letter | Marketplace Connectors |
| `GET` | `/marketplace-connectors/supported` | Supported Connectors | Marketplace Connectors |
| `POST` | `/marketplace-connectors/sync-due` | Sync Due | Marketplace Connectors |
| `GET` | `/marketplace-connectors/sync-runs` | List Sync Runs | Marketplace Connectors |
| `GET` | `/marketplace-connectors/sync-runs/{sync_run_id}` | Get Sync Run | Marketplace Connectors |
| `POST` | `/marketplaces/publish` | Publish |  |
| `DELETE` | `/marketplaces/remove` | Remove |  |
| `PUT` | `/marketplaces/update` | Update |  |
| `POST` | `/memory` | Create Memory |  |
| `GET` | `/memory/{agent}` | Read Memory |  |
| `GET` | `/orchestrate` | History |  |
| `POST` | `/orchestrate` | Orchestrate |  |
| `GET` | `/orchestrator` | History |  |
| `POST` | `/orchestrator/execute` | Execute |  |
| `POST` | `/performance-ingestion/batch` | Ingest Batch | Performance Ingestion |
| `POST` | `/performance-ingestion/events` | Ingest Event | Performance Ingestion |
| `GET` | `/performance-ingestion/history` | History | Performance Ingestion |
| `POST` | `/performance-ingestion/mock-collector` | Collect Mock | Performance Ingestion |
| `GET` | `/performance-ingestion/summary` | Summary | Performance Ingestion |
| `GET` | `/performance-ingestion/{ingestion_id}` | Get Ingestion | Performance Ingestion |
| `GET` | `/products` | Products | Products |
| `POST` | `/products` | Create | Products |
| `GET` | `/products/{sku}` | Product | Products |
| `GET` | `/publication` | History |  |
| `POST` | `/publication/process` | Process |  |
| `POST` | `/publication/queue` | Add Product |  |
| `POST` | `/scheduler-worker/process` | Process Scheduler | Scheduler Worker |
| `GET` | `/scheduler/health` | Scheduler Health |  |
| `POST` | `/scheduler/run` | Run Scheduler |  |
| `GET` | `/security` | History |  |
| `POST` | `/security/check` | Check |  |
| `GET` | `/shared-memory` | List Memory |  |
| `POST` | `/shared-memory` | Create Memory |  |
| `GET` | `/workflow-executions` | Workflow Executions | Intelligent Workflow |
| `GET` | `/workflow-executions/{run_id}` | Workflow Execution | Intelligent Workflow |
| `POST` | `/workflow/advance` | Advance Workflow |  |
| `POST` | `/workflow/intelligent-run` | Intelligent Run | Intelligent Workflow |
| `POST` | `/workflow/start` | Start Workflow |  |
| `GET` | `/workflow/{sku}` | Workflow Status |  |
