# Design

## Context
Existing ChatGPT schedule owns extraction, analysis and delivery. Missing reports and incomplete sources demonstrate a delivery reliability gap. GAS code has been prepared previously, but production deployment is not verified. Treat historical runtime explanations as hypotheses, not established platform defects.

## Decisions
1. GAS first: batch read configured Sheets, normalize Asia/Taipei dates, validate schemas, deduplicate stable keys, preserve source dates and coverage. Use LockService, persistent checkpoints and bounded exponential backoff with jitter. Respect execution and service quotas; resume in subsequent invocations.
2. Private Drive snapshot: versioned JSON with reportDate, cutoff, schemaVersion, source coverage, provenance, checksum and runId. Publish READY manifest only after read-back validation; bind manifest to immutable file ID and checksum. No public raw JSON.
3. AI reads one validated snapshot, distinguishes facts from commentary, labels missing/stale inputs and generates Markdown. ChatGPT remains initial analysis engine; API-based analysis is optional and separately budgeted.
4. State machine: PENDING -> EXTRACTING -> DATA_READY -> ANALYZING -> REPORT_READY -> COMMITTED -> VERIFIED -> DEPLOYED. Persist per-stage attempts, timestamps, input/output hashes and errors. RETRY_WAIT resumes failed stage; FAILED requires alert after bounded attempts. Use date+snapshot hash as idempotency key; protect concurrent runs and stale leases.
5. Delivery: validate nonempty Markdown, exact H1 date, coverage and privacy; commit only intended report path; read back exact commit and compare content; verify Pages workflow and deployed revision. Completed scheduler status is not delivery proof.
6. Independent watchdog checks seven Taipei calendar days, deadlines, missing/partial reports, authorization and deployment. Backfill separate from daily critical path; no authorization bypass.
7. n8n deferred: adopt if repeated scheduled-agent failures persist after ETL separation or multi-workflow orchestration, durable retries, notifications or model routing require it. Evaluate hosted vs self-hosted, secrets, database, backups, cost and AI API usage. GAS can remain extraction adapter.

## Rollout
Deploy GAS privately and test two dates; shadow AI snapshot flow; verify seven consecutive due reports before retiring V1. Proposed timing: ETL 21:40, readiness 22:10, analysis 22:15, recovery 22:45, watchdog 23:30 Taipei; adjust to actual source publication and GAS trigger jitter. Preserve existing schedules until approved cutover. Rollback restores prior schedule without deleting snapshots or reports.

## Risks
GAS quotas and trigger jitter; late source data; snapshot size; AI early termination remains possible; GitHub conflicts and Pages delays. Use explicit coverage, bounded work, resumability, and separate delivery checkpoint. No claim of exactly-once external side effects; reconcile before retry.


## Call flow (proposed)

```mermaid
flowchart TD
    T[ETL trigger] --> G[GAS ETL]
    G -->|Batch read| S[Google Sheets]
    G -->|Validate and persist| D[Private Drive snapshot and READY manifest]
    D -->|Validated snapshot| A[AI analysis]
    A -->|Markdown| V[Delivery validator]
    V -->|Commit and read back| R[GitHub repository]
    R --> P[GitHub Actions and Pages]
    G --> C[(Durable checkpoints)]
    A --> C
    V --> C
    P -->|Deployment status| W[Independent watchdog]
    C --> W
    W -->|Alert| U[Operator]
    W -->|Eligible recovery| Q[Recovery worker]
    Q -->|Resume failed stage| C
```

## Sequence diagram (proposed)

```mermaid
sequenceDiagram
    participant T as ETL trigger
    participant G as GAS
    participant S as Sheets
    participant D as Private Drive
    participant C as Checkpoints
    participant A as AI analysis
    participant V as Delivery worker
    participant R as GitHub
    participant P as Pages
    participant W as Watchdog
    T->>G: Start daily extraction
    G->>C: Acquire lease and record EXTRACTING
    G->>S: Batch read
    alt Extraction valid
        S-->>G: Source rows
        G->>D: Write snapshot and verify checksum
        G->>D: Publish READY manifest
        G->>C: DATA_READY
        A->>D: Read and validate snapshot
        A->>C: ANALYZING
        A->>C: Persist validated report and REPORT_READY
        V->>C: Load report checkpoint
        V->>R: Commit intended report
        alt Commit and read-back verified
            R-->>V: Commit SHA and content
            V->>C: COMMITTED then VERIFIED
            R-->>P: Trigger asynchronous deployment
            W->>P: Verify deployed revision
            alt Deployment successful
                W->>C: DEPLOYED
            else Deployment failed or overdue
                W->>C: Record failure and alert
            end
        else Delivery failure
            V->>C: RETRY_WAIT or FAILED
            Note over V,C: Reconcile commit before bounded retry
        end
    else Extraction failure
        G->>C: RETRY_WAIT or FAILED
        Note over G,C: Resume extraction from checkpoint
    end
    W->>C: Check overdue stages and coverage
    Note over W,C: Authorization blockers require human approval
```
