#!/usr/bin/env python3
"""PreToolUse guard for the Bash tool: refuse pull-request merges.

Reads the hook payload (JSON on stdin) and exits 2 -- blocking the call --
when a ``gh pr merge`` appears on the command line, in any command of the
line, whatever global flags gh carries before its subcommand. Merging a
pull request stays a human decision. Any other input exits 0 so the
guard never bricks ordinary shell use.

Registered in .claude/settings.json under hooks.PreToolUse (Bash matcher)
as ``"$CLAUDE_PROJECT_DIR"/scripts/block_pr_merge.py``. It lives outside
.claude/hooks/ because the harness of this workspace refuses agent writes
there; the file is still a file of this repository, as the mission asks.
"""

import json
import shlex
import sys

SEPARATORS = ";|&()\n"
# Global options of gh whose value is the next word.
GH_VALUE_OPTIONS = {"-R", "--repo", "--hostname"}


def split_commands(line: str) -> list[list[str]]:
    """The words of each command of a shell line, quotes removed."""
    lexer = shlex.shlex(line, posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    commands: list[list[str]] = [[]]
    try:
        for word in lexer:
            if word and set(word) <= set(SEPARATORS):
                commands.append([])
            else:
                commands[-1].append(word)
    except ValueError:  # unbalanced quotes: read the line as one command
        return [line.split()]
    return commands


def pr_arguments(words: list[str]) -> list[list[str]]:
    """What follows ``gh [global options] pr``, for each gh of the line."""
    found: list[list[str]] = []
    for start, word in enumerate(words):
        if word.rsplit("/", 1)[-1] != "gh":
            continue
        rest = words[start + 1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in GH_VALUE_OPTIONS else rest[1:]
        if rest[:1] == ["pr"]:
            found.append(rest[1:])
    return found


def merges_pull_request(arguments: list[str]) -> bool:
    """True when the subcommand of a ``gh pr`` call is ``merge``."""
    rest = arguments
    while rest and rest[0].startswith("-"):
        rest = rest[2:] if rest[0] in GH_VALUE_OPTIONS else rest[1:]
    return rest[:1] == ["merge"]


def merges(command: str) -> bool:
    return any(
        merges_pull_request(args)
        for words in split_commands(command)
        for args in pr_arguments(words)
    )


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = payload["tool_input"]["command"]
    except (json.JSONDecodeError, KeyError, TypeError):
        # Not a Bash-shaped payload: nothing to guard, let the call through.
        return 0
    if isinstance(command, str) and merges(command):
        print(
            "blocked: `gh pr merge` merges a pull request; "
            "merges belong to the human maintainers.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
