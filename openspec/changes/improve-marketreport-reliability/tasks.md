# Implementation tasks

## 1. ETL
- [ ] Review existing GAS V2 code and source mappings; correct semantic column mismatches.
- [ ] Configure private source registry, scopes and Drive destination.
- [ ] Implement batch reads, date filtering, deduplication and coverage.
- [ ] Validate immutable snapshot and READY manifest with checksum.
- [ ] Test quota errors, locking, retries, resume and duplicate execution.

## 2. Analysis
- [ ] Read one validated snapshot; reject mismatched date/hash.
- [ ] Generate Markdown with source dates, gaps and provenance.
- [ ] Persist analysis checkpoint and validate privacy and report schema.

## 3. Delivery and monitoring
- [ ] Implement idempotent commit, read-back and Pages verification.
- [ ] Persist stage state and recovery; separate historical backfill.
- [ ] Implement independent watchdog and actionable alerts.
- [ ] Test failures at each stage, including authorization and deployment.

## 4. Rollout
- [ ] Obtain deployment authorization and test two historical dates.
- [ ] Shadow production and verify seven consecutive due reports.
- [ ] Approve cutover and rollback plan before changing schedules.
- [ ] Evaluate n8n adoption criteria and API costs if failures persist.
