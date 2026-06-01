"""splitwise-lite — a tiny dependency-free bill-splitting ledger.

This is the sample application the 4-agent pipeline operates on. The version
committed here is the **post-pipeline (fixed)** state. The pre-pipeline
(buggy) state and the exact seeded defects are documented in
``context/bugs/001/bug-context.md`` and reproduced as before/after snippets in
the pipeline artifacts.
"""

__all__ = ["calculator", "parser", "store", "cli"]
