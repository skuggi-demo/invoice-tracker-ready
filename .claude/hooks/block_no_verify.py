#!/usr/bin/env python3
"""PreToolUse guard for the Bash tool: refuse commit-hook bypasses.

Reads the hook payload (JSON on stdin) and exits 2 -- blocking the call --
when a ``git commit`` of the command line skips the commit hooks: with
``--no-verify``, or its short form ``-n``, alone or clustered (``-an``).

Each command of the line is read on its own, so the ``-n`` of another
command, or a flag quoted in a commit message, does not count. Any other
input exits 0 so the guard never bricks ordinary shell use.
"""

import json
import shlex
import sys

FULL_FLAG = "--no-verify"
# git takes a long flag cut short as long as it stays unambiguous.
SHORTEST_FULL_FLAG = "--no-veri"
SEPARATORS = ";|&()\n"
# Options whose value is the next word.
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
COMMIT_VALUE_OPTIONS = {
    "--message", "--file", "--author", "--date", "--template", "--fixup",
    "--squash", "--cleanup", "--trailer", "--reuse-message",
    "--reedit-message", "--pathspec-from-file",
}
# Short flags with a value: the rest of the cluster, or else the next word.
SHORT_VALUE_FLAGS = "cCFmt"
# Short flags whose value can only be the rest of the cluster.
SHORT_ATTACHED_FLAGS = "Su"


def split_commands(line: str) -> list[list[str]]:
    """The words of each command of a shell line, quotes removed."""
    line = line.replace("\\\n", "")  # a line continued with a backslash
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


def commit_arguments(words: list[str]) -> list[str]:
    """What follows ``git [options] commit``, or nothing for another command."""
    for start, word in enumerate(words):
        if word.rsplit("/", 1)[-1] != "git":
            continue
        rest = words[start + 1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in GIT_VALUE_OPTIONS else rest[1:]
        if rest and rest[0] == "commit":
            return rest[1:]
    return []


def skips_hooks(arguments: list[str]) -> bool:
    """True when the arguments of a ``git commit`` hold the no-verify flag."""
    words = iter(arguments)
    for word in words:
        if word == "--":
            return False
        if word.startswith("--"):
            if word.startswith(SHORTEST_FULL_FLAG) and FULL_FLAG.startswith(word):
                return True
            if word in COMMIT_VALUE_OPTIONS:
                next(words, None)
        elif word.startswith("-"):
            for position, flag in enumerate(word[1:], start=2):
                if flag == "n":
                    return True
                if flag in SHORT_VALUE_FLAGS and position == len(word):
                    next(words, None)
                if flag in SHORT_VALUE_FLAGS + SHORT_ATTACHED_FLAGS:
                    break
    return False


def bypasses_hooks(command: str) -> bool:
    return any(
        skips_hooks(commit_arguments(words)) for words in split_commands(command)
    )


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = payload["tool_input"]["command"]
    except (json.JSONDecodeError, KeyError, TypeError):
        # Not a Bash-shaped payload: nothing to guard, let the call through.
        return 0
    if isinstance(command, str) and bypasses_hooks(command):
        print(
            "blocked: `git commit --no-verify` (or `-n`) skips the commit "
            "hooks; commit without the flag instead.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
