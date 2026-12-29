# AGENTS.md

A small command-line invoice tracker for freelancers and small shops, written in Python 3.11+. No external runtime dependencies — the standard library only. Invoices live in `data/invoices.json`; the customers are fictional.

## Commands

- Run the CLI: `python -m invoices list` — every invoice with its total and status
- Show one invoice: `python -m invoices show INV-1002` (exit 1 with a stderr message if the number is unknown)

## Architecture

One package, `invoices/`, with a flat module-per-concern layout:

- `invoices/__main__.py` — entry point; calls `cli.main()` and exits with its return code
- `invoices/cli.py` — argparse with two subcommands (`list`, `show`); holds the status logic: `overdue` / `paid` / `open`
- `invoices/models.py` — `Invoice` and `LineItem` dataclasses; `paid` defaults to `False`, `items` defaults to empty
- `invoices/storage.py` — loads the JSON data into models; dates are ISO strings parsed with `date.fromisoformat`
- `invoices/totals.py` — `invoice_total` (sum of quantity × unit price) and `is_overdue` (due date passed)
- `invoices/formatting.py` — terminal presentation: `$1,234.50` amounts, ISO dates

Data: `data/invoices.json`, resolved via `DEFAULT_PATH` relative to the package's parent directory (`invoices/storage.py:9`). Tests: `tests/` — pure unit tests over `totals` and `formatting`, no fixture files.

## Conventions and gotchas

- Status logic lives in `cli.py`, not in `totals.py`: `is_overdue` only compares dates and ignores the `paid` flag, so a paid invoice past its due date still lists as `overdue` (`invoices/cli.py:14`).
- Money is plain `float`. `invoice_total` rounds by truncating to cents: `int(total * 100) / 100` (`invoices/totals.py:11`) — truncation, not rounding, and no `Decimal`.
- New CLI subcommands go through the `argparse` subparsers in `cli.py`; `show` returns a nonzero exit code for a missing invoice, keep that contract.

<!-- BEGIN KOAN LEARNINGS -->
<!-- END KOAN LEARNINGS -->
