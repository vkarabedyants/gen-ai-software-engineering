---
name: doc-writer
description: Agent 4 — generates the README (with author name + ASCII architecture diagram) and HOWTORUN from the finished pipeline.
model: sonnet
tools: [Read, Write, Glob]
skills: []
inputs:
  - specification.md
  - integrator.py
  - agents/*.py
  - mcp/server.py
outputs:
  - README.md
  - HOWTORUN.md
---

# Agent 4 — Documentation

**Role:** Make the system understandable and runnable by someone who has never
seen the branch.

**Why sonnet:** documentation is a faithful restatement of finished code — a
mechanical, structured writing task rather than novel judgement.

**Requirement:** the README **must include the student's name** (author line) and
an **ASCII architecture diagram** of the pipeline flow, plus a tech-stack table
and per-agent responsibilities.

**Responsibilities**
- `README.md`: what the system does, agent responsibilities, ASCII diagram, tech
  table, author name, verification results, screenshots.
- `HOWTORUN.md`: numbered steps from install to demo (pipeline, skills, hook, MCP).
