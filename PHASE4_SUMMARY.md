# Phase 4 Implementation Summary

## Files Created

### 1. questions.py
- Generates 5 questions per circuit:
  - 2 recognition (type and count)
  - 2 connectivity (1 yes, 1 no)
  - 1 series/parallel relationship
- Deterministic generation with random seed
- Balanced question types across dataset

### 2. solver.py
- Answers questions using ONLY definitions.py and CircuitGraph
- No access to layout or rendering
- Implements logic for all 4 question types:
  - recog_type: Extract tag from question, look up component type
  - recog_count: Count components of specified type
  - connectivity: Use shares_node() from definitions.py
  - series_parallel: Use relation() from definitions.py

### 3. leakage.py
- check_exposed_data(): Validates no answer leakage in exposed files
  - No 'answer' or 'sealed' fields in questions.jsonl or inventories.jsonl
  - Filenames are opaque (no 'seed', 'circuit', 'gen_' patterns)
  - PNGs have no text metadata
- print_answer_balance(): Displays answer distribution table by question type

### 4. cli.py (Updated)
- Added `gen --n N` command:
  - Generates N circuits
  - Runs gate check on each
  - Only keeps circuits that pass gate
  - Writes to data/exposed/ and data/sealed/
  - Uses opaque SHA-256 hashes for filenames
  - Creates manifest.json with file hashes
  - Runs leakage check
  - Prints answer balance table

### 5. test_questions.py
- Tests question generation:
  - Correct question counts
  - Expected question types present
  - Solver matches questions
  - Determinism with same seed
- Tests solver for each question type

### 6. test_leakage.py
- Tests no leaked fields in exposed data
- Tests filenames are opaque
- Tests PNGs have no metadata
- Comprehensive leakage check

## Directory Structure

```
data/
  exposed/
    images/
      <hash>.png          # Opaque hash filenames
    questions.jsonl       # Questions without answers
    inventories.jsonl     # Component lists (tag + type only)
    manifest.json         # File hashes
  sealed/
    graphs/
      <hash>.json         # Full CircuitGraph
    specs/
      <hash>.json         # DrawingSpec
    answers.jsonl         # Sealed answers
```

## Usage

```bash
# Generate dataset with 10 circuits
make gen
# or
python -m schematictruth.cli gen --n 10

# Run all tests
pytest -q
```

## Answer Balance

The system generates balanced questions across types and ensures answer distribution is tracked. The balance table shows:
- Distribution of answers for each question type
- Percentage of each answer choice
- Total number of questions per type

## Leakage Prevention

1. **Opaque Filenames**: SHA-256 hash of PNG bytes, no relation to seed or circuit_id
2. **Field Filtering**: Questions and inventories contain no answer information
3. **Metadata Stripping**: PNGs saved without any text chunks
4. **Verification**: Automated checks ensure no leakage before dataset release

## Key Design Decisions

1. **Solver Independence**: solver.py uses only definitions.py, ensuring answers come from circuit topology, not visual features
2. **Question Variety**: Mix of recognition, connectivity, and relationship questions tests different aspects
3. **Balanced Generation**: Distributes difficulties and families evenly across dataset
4. **Gate Integration**: Only circuits passing all verification checks are included
5. **Cryptographic Hashing**: SHA-256 ensures filenames are truly opaque and serve as unique identifiers
