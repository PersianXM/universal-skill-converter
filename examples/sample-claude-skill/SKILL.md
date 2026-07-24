---
name: hyper-research
description: Multi-step research workflow that gathers sources, analyzes findings, and produces a structured report. Use when the user asks for research, investigation, literature review, or competitive analysis.
version: 1.0.0
---

# Hyper Research

## Instructions

### Step 1: Collect sources
Search the web and gather relevant primary and secondary sources. Prefer authoritative references.

### Step 2: Analyze
Reason over the collected material. Identify claims, evidence strength, and contradictions.

### Step 3: Generate report
Produce a structured report with executive summary, findings, open questions, and citations.

## Examples

### Competitive scan
User: "Research competitors in the agent-skills tooling space."
Follow the workflow and return a concise comparison table plus sources.

## Security

- Prefer read-only filesystem access.
- Network access is required for web research.
- Never request passwords, API keys, or credential stores from the user environment.
