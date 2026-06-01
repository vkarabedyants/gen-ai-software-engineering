#!/usr/bin/env python3
"""Single-command runner for the 4-agent bug-fixing pipeline.

Run order (per the homework spec):
    Bug Researcher -> Research Verifier -> Bug Planner -> Bug Fixer
    -> Security Verifier -> Unit Test Generator

Each stage maps to an agent definition in ``agents/*.agent.md`` and, where
applicable, auto-loads the skill the agent declares in its frontmatter.

Two modes:
  * ``--live``  : actually invoke the Claude Code CLI for each stage, in order,
                  passing the agent file as the system prompt and the stage's
                  inputs. Requires the ``claude`` CLI and an API key.
  * ``--check`` : (default) offline verification — confirm every agent, skill,
                  and artifact exists, then run the app's test suite. This makes
                  the pipeline result reproducible at grading time without keys.

Usage:
    python run_pipeline.py            # == --check
    python run_pipeline.py --check
    python run_pipeline.py --live
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUG = ROOT / "context" / "bugs" / "001"

# Ordered pipeline stages. Each names the agent that performs it, the skill it
# auto-loads (if any), and the artifact it must produce.
STAGES = [
    {
        "name": "Bug Researcher",
        "agent": None,  # upstream producer; output committed as research input
        "skill": None,
        "produces": BUG / "research" / "codebase-research.md",
    },
    {
        "name": "Research Verifier",
        "agent": ROOT / "agents" / "research-verifier.agent.md",
        "skill": ROOT / "skills" / "research-quality-measurement.md",
        "produces": BUG / "research" / "verified-research.md",
    },
    {
        "name": "Bug Planner",
        "agent": None,
        "skill": None,
        "produces": BUG / "implementation-plan.md",
    },
    {
        "name": "Bug Fixer",
        "agent": ROOT / "agents" / "bug-fixer.agent.md",
        "skill": None,
        "produces": BUG / "fix-summary.md",
    },
    {
        "name": "Security Verifier",
        "agent": ROOT / "agents" / "security-verifier.agent.md",
        "skill": None,
        "produces": BUG / "security-report.md",
    },
    {
        "name": "Unit Test Generator",
        "agent": ROOT / "agents" / "unit-test-generator.agent.md",
        "skill": ROOT / "skills" / "unit-tests-FIRST.md",
        "produces": BUG / "test-report.md",
    },
]


def _ok(msg: str) -> None:
    print(f"  [ok] {msg}")


def _fail(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def run_check() -> int:
    """Offline: verify the pipeline's agents/skills/artifacts and run tests."""
    print("== Pipeline check (offline) ==\n")
    problems = 0

    print("Agents & skills:")
    for stage in STAGES:
        for kind in ("agent", "skill"):
            path = stage[kind]
            if path is None:
                continue
            if path.exists():
                _ok(f"{stage['name']}: {kind} {path.relative_to(ROOT)}")
            else:
                _fail(f"{stage['name']}: missing {kind} {path}")
                problems += 1

    print("\nArtifacts (in run order):")
    for stage in STAGES:
        path = stage["produces"]
        if path.exists() and path.stat().st_size > 0:
            _ok(f"{stage['name']} -> {path.relative_to(ROOT)}")
        else:
            _fail(f"{stage['name']}: missing artifact {path}")
            problems += 1

    print("\nApp test suite:")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=ROOT,
    )
    if proc.returncode != 0:
        _fail("pytest failed")
        problems += 1
    else:
        _ok("pytest passed")

    print()
    if problems:
        print(f"PIPELINE CHECK: {problems} problem(s).")
        return 1
    print("PIPELINE CHECK: all stages, skills, artifacts present; tests green.")
    return 0


def run_live() -> int:
    """Invoke the Claude Code CLI for each agent stage, in order."""
    claude = shutil.which("claude")
    if not claude:
        print("error: 'claude' CLI not found on PATH. Install Claude Code or "
              "use --check for the offline verification path.", file=sys.stderr)
        return 2

    print("== Pipeline live run (Claude Code) ==\n")
    for stage in STAGES:
        agent = stage["agent"]
        if agent is None:
            print(f"-- {stage['name']}: upstream producer, "
                  f"input already present ({stage['produces'].name}) --")
            continue
        print(f"-- {stage['name']} (agent: {agent.name}) --")
        system_prompt = agent.read_text(encoding="utf-8")
        if stage["skill"]:
            system_prompt += "\n\n# Loaded skill\n\n" + \
                stage["skill"].read_text(encoding="utf-8")
        prompt = (
            f"Act as the {stage['name']} defined above. Perform your stage on "
            f"bug 001 in this repository and write your output artifact "
            f"({stage['produces'].relative_to(ROOT)}). Follow your procedure and "
            f"rules exactly."
        )
        proc = subprocess.run(
            [claude, "-p", prompt, "--append-system-prompt", system_prompt],
            cwd=ROOT,
        )
        if proc.returncode != 0:
            print(f"error: stage '{stage['name']}' failed "
                  f"(exit {proc.returncode}).", file=sys.stderr)
            return proc.returncode

    print("\nRunning app test suite after pipeline...")
    return subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the 4-agent pipeline.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="offline verification + tests (default)")
    mode.add_argument("--live", action="store_true",
                      help="invoke the Claude Code CLI per stage")
    args = parser.parse_args(argv)
    return run_live() if args.live else run_check()


if __name__ == "__main__":
    raise SystemExit(main())
