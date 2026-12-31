# Improve MarketReport delivery reliability

## Why
Daily reports have been missing despite scheduled runs reporting Completed. Prior diagnostics suggest premature termination between tool discovery and connector invocation; the underlying runtime cause is not proven. Interactive bounded reads and template generation succeeded. Separate deterministic ETL and delivery from AI reasoning.

## What Changes
- Introduce GAS ETL for nine existing Sheets and configurable future sources.
- Store validated daily structured JSON privately in Drive.
- Reduce AI workload to analysis of a validated snapshot.
- Add durable delivery checkpoints, bounded retries, independent watchdog and backfill.
- Defer n8n until orchestration requirements justify it.

## Capabilities
- marketreport-pipeline: deterministic extraction, analysis handoff, verified delivery and recovery.

## Impact
Preserve existing reports/YYYY-MM-DD.md and GitHub Pages. No production deployment or schedule change is authorized by this proposal alone. Public repository must never contain private raw data, credentials or private source identifiers.
