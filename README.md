# OrderRelay: How to Run

A Python discrete-event simulation (DES) framework for the OrderRelay system.
This is a skeleton: parts of it are intentionally unfinished (see "Current status").

For the project background, modeling rules and station table, see
[`docs/PROJECT_OVERVIEW.md`](docs/PROJECT_OVERVIEW.md).

## Requirements

- Python **3.11 or newer**
- No runtime dependencies (standard library only)
- `pytest` and `pytest-cov` for running tests (listed in `requirements.txt`)

## Setup after downloading

1. Unzip the archive and open a terminal in the project folder
   (the one containing this README).

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - Windows (cmd): `.venv\Scripts\activate.bat`
   - macOS / Linux: `source .venv/bin/activate`

3. Install the dependencies and the project itself:

   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```

   (Alternative, one step: `pip install -e ".[dev]"`)

## Run the tests

```bash
python -m pytest
```

## Run the simulator

```bash
python -m orderrelay
```

## Current status

The entry point (`orderrelay/__main__.py`) is still a TODO, so
`python -m orderrelay` currently raises `NotImplementedError`. That is expected
until the engine and stations are implemented. Passing starter tests only means
the basic interfaces work, not that the simulator is complete or validated.

## Project layout

| Path | Contents |
|---|---|
| `orderrelay/` | Source code (simulation kernel, queue models, system, metrics, experiments, verification) |
| `tests/` | Unit, integration and verification tests |
| `docs/` | Project overview, interface contract, work division, plan and open design questions |
| `requirements.txt` | Python version note and test tools |
| `pyproject.toml` | Package metadata and pytest configuration |
