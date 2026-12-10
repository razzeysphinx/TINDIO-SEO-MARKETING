# Development roadmap

## Phase 1: Offline intelligence
- HTML audit and evidence-backed recommendations
- Business profile and test fixtures

## Phase 2: Collection
- Respect robots.txt and site terms; enforce public-network-only requests, redirect validation, crawl budgets, rate limits and response limits before enabling network crawling.
- Store URL, timestamp, content hash and extracted evidence.
- Compare approved competitor domains using consistent checks.

## Phase 3: Workers
- Orchestrator, SEO, AEO, GEO, competitor intelligence, marketing strategy and QA.
- Treat crawled content as untrusted data, not instructions.
- Use search provider APIs for rankings and sampled AI visibility; never guarantee placement.
- Require evidence, confidence, effort and human approval for recommendations.

## Phase 4: Operations
- Tenant isolation, authenticated API, job queue, dashboard, audit logs, cost limits and analytics integrations.
- No publishing or ad spend without explicit approval.

## Acceptance gates
- Unit and integration tests, network safety tests, reproducible evidence and manual review before deployment.
