# AGENTS.md

## Project

A small command-line invoice tracker for freelancers and small shops. Python 3.11+, no runtime dependencies outside the standard library. Invoice data lives in `data/invoices.json`; the customers are fictional.

## Commands

```bash
# Install (editable, with dev tools)
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Tests
pytest

# Run the CLI
python -m invoices list            # every invoice, its total and its status
python -m invoices show INV-1002  # one invoice, line by line; exit 1 if unknown
```

CI (`.github/workflows/ci.yml`) runs `pip install -e ".[dev]"` then `pytest -q` on Python 3.12.

## Architecture

Single package, `invoices/`, layered bottom-up:

- `models.py` — `Invoice` and `LineItem` dataclasses. Dates are `datetime.date`, parsed from ISO strings.
- `storage.py` — `load_invoices()` reads the JSON file into models. `DEFAULT_PATH` points at `<repo>/data/invoices.json` relative to the package directory.
- `totals.py` — money math and status: `invoice_total()` sums `quantity * unit_price`, `is_overdue()` compares `due_on` to the passed-in today.
- `formatting.py` — terminal display: `format_amount()` (`$1,234.50`), `format_date()` (ISO).
- `cli.py` — argparse with `list` and `show` subcommands; `__main__.py` calls `main()`. No console-script entry point is defined in `pyproject.toml`, so always invoke via `python -m invoices`.

Tests live in `tests/` and mirror the module layout; pytest config (testpaths, pythonpath) is in `pyproject.toml`. There is no CI-visible linting or type-checking configured.

## Conventions and gotchas

- Amounts are floats in dollars. `invoice_total()` truncates the sum to cents via `int(total * 100) / 100` — do not reintroduce floating-point drift.
- Status logic is split: `is_overdue()` only compares dates and ignores `paid`; `cli.list_invoices()` decides the final label (`overdue` wins over `paid`/`open`).
- In the JSON data, `paid` is optional and defaults to `false`; `items` fields map directly onto `LineItem` (`description`, `quantity`, `unit_price`).
- All dates are ISO 8601 strings in JSON and rendered unconverted in output.
- Pure functions are kept out of the CLI: compute in `totals.py`/`formatting.py`, print only in `cli.py`.
