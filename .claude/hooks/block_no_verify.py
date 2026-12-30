#!/usr/bin/env python3
"""PreToolUse guard for the Bash tool: refuse commit-hook bypasses.

Reads the hook payload (JSON on stdin) and exits 2 -- blocking the call --
when the command would run ``git commit`` while skipping the commit hooks:
that is, when it carries ``--no-verify`` spelled out in full, or its short
form ``-n``, alone or clustered with other short flags (``-an``).

Any other input exits 0 so the guard never bricks ordinary shell use.
"""

import json
import re
import sys

FULL_FLAG = "--no-verify"
GIT_COMMIT = re.compile(r"\bgit\s+commit\b")
# git commit short flags that take the rest of the cluster as their value;
# a `-n` behind one of them is data, not the --no-verify flag.
VALUE_FLAGS = frozenset("cCFmStu")


def has_short_no_verify(token: str) -> bool:
    """True when a single-dash token contains the -n (no-verify) flag."""
    if not token.startswith("-") or token.startswith("--"):
        return False
    for ch in token[1:]:
        if ch == "n":
            return True
        if ch in VALUE_FLAGS:
            return False
    return False


def bypasses_hooks(command: str) -> bool:
    if FULL_FLAG in command:
        return True
    # `-n` is checked only inside a `git commit` line, so that ordinary
    # commands like `echo -n` keep working.
    return bool(
        GIT_COMMIT.search(command)
        and any(has_short_no_verify(tok) for tok in command.split())
    )


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = payload["tool_input"]["command"]
    except (json.JSONDecodeError, KeyError, TypeError):
        # Not a Bash-shaped payload: nothing to guard, let the call through.
        return 0
    if bypasses_hooks(command):
        print(
            "blocked: `git commit --no-verify` (or `-n`) skips the commit "
            "hooks; commit without the flag instead.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
