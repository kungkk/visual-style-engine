# Visual Style Engine

A deterministic, UI-independent core for the `/visual-style` visual-direction system.

## Scope

The initial implementation is deliberately limited to the core preset vertical slice:

- versioned preset contract and validation;
- a file-based curated preset registry;
- deterministic resolution with leaf-level overrides;
- read-only preview receipts;
- automated tests for safeguards and override isolation.

This repository is separate from Prompt Studio and Reference Resolution Engine.

## Status

Implementation is in progress. No application adapter, MCP server, UI, database, or visual renderer is claimed by this repository yet.

See the project specification maintained in Notion for the approved G1–G6 architecture and safeguards.
