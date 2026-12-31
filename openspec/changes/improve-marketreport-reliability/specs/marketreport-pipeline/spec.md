# MarketReport pipeline

## ADDED Requirements

### Requirement: Deterministic extraction
The system SHALL batch-read configured sources, normalize dates in Asia/Taipei, deduplicate records and record source coverage.
#### Scenario: Late or missing source
- **WHEN** a source has no matching data by cutoff
- **THEN** the snapshot SHALL mark it missing or stale without fabricating data.

### Requirement: Private validated snapshot
The system SHALL store versioned structured JSON privately and publish READY only after schema, date and checksum validation.
#### Scenario: Corrupt snapshot
- **WHEN** checksum or date validation fails
- **THEN** analysis SHALL NOT consume the snapshot and the failure SHALL be recorded.

### Requirement: Resumable workflow
The system SHALL persist stage checkpoints, attempt counts and errors, use bounded retries and reconcile external side effects before retrying.
#### Scenario: Delivery interrupted
- **WHEN** analysis succeeded but delivery failed
- **THEN** recovery SHALL reuse the validated analysis rather than repeat extraction.

### Requirement: Analysis isolation
AI SHALL analyze the validated snapshot and label source gaps, dates and commentary.
#### Scenario: Partial coverage
- **WHEN** optional sources are missing
- **THEN** the report SHALL disclose coverage and follow configured minimum-source policy.

### Requirement: Verified delivery
The system SHALL validate Markdown, commit only the intended report, verify exact content by read-back and confirm Pages deployment before marking DEPLOYED.
#### Scenario: Scheduler completes without commit
- **WHEN** a scheduled run ends without verified delivery
- **THEN** it SHALL NOT count as successful delivery.

### Requirement: Independent monitoring
The watchdog SHALL check seven Taipei calendar days and alert on overdue gaps, insufficient sources, verification failures, authorization blockers and failed or overdue deployment.
#### Scenario: Healthy delivery
- **WHEN** all due reports and deployments pass validation
- **THEN** the watchdog SHALL remain quiet.

### Requirement: Privacy and authorization
The system SHALL keep credentials and private raw data out of the public repository and respect authorization boundaries.
#### Scenario: Authorization required
- **WHEN** an operation requires human approval
- **THEN** it SHALL stop the affected operation and report the blocker without bypassing approval.
