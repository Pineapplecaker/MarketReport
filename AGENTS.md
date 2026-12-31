# Agent instructions

Applies to all contributors and AI coding agents in this repository.

## OpenSpec design standard

Every OpenSpec design.md MUST contain both a Mermaid call flow diagram (flowchart) and a Mermaid sequence diagram (sequenceDiagram), even for small changes. Show actual proposed components, call direction, system boundaries, data flow, sync/async behavior, and relevant success, failure, retry and recovery paths. Label proposed versus existing behavior. For changes without runtime calls, diagram the authoring or operational workflow and explain why. Keep diagrams consistent with the prose and specs; validate Mermaid syntax before completion. Add state, ER or deployment diagrams when relevant. Never include secrets or private identifiers.

Read openspec/config.yaml before authoring or reviewing OpenSpec changes. Do not mark a design complete without both diagrams.
