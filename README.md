# SchematicTruth

Vision model benchmarking on synthetic circuit diagrams with verified answers.

## Setup

```powershell
# Create virtual environment (Python 3.11)
uv venv .venv --python 3.11

# Install dependencies  
uv pip install -r requirements.txt

# Run tests
$env:PYTHONPATH = "src"; uv run pytest -q
```

## Project Structure

- `src/schematictruth/` - Core modules
- `tests/` - Test suite
- `configs/` - Configuration files
- `data/exposed/` - Hashed images and questions (no answers)
- `data/sealed/` - Ground truth answers
- `results/` - Benchmark results
- `audit/` - Audit trails
- `docs/` - Documentation

## Makefile Targets

- `make test` - Run test suite
- `make gen` - Generate dataset
- `make verify` - Verify dataset integrity
- `make run` - Run benchmark
- `make analyze` - Analyze results
