
# Knowledge Repository Validator (KRV)

## Overview

Developed for Unit 5 of the MSIT 5910 Capstone project, the Knowledge Repository Validator supports M1 (Knowledge Management) and M4 (Decision Support and Validation).

The component performs read-only structural verification of a local copy of the structured Word knowledge repository. It does not modify documents, connect to OneDrive, validate factual claims, or approve knowledge changes.

## Installation

Requires Python 3.11 or later. From the project root directory, install the required dependencies:

```sh
python -m pip install -r requirements.txt
```

## Execution

```sh
python src/knowledge_validator.py "path/to/Healthcare_IT_Knowledge_Repository.docx" --version 2.1 --records 32 --sources 15
```

The expected record and source counts are specific to the repository baseline. The expected version must be independently established before execution.

The parser supports the current paragraph-based DOCX repository schema, including pipe-delimited headings and metadata, explicit section markers, and comma-delimited references.

## Preservation Verification

An optional comparison against a previously approved repository can be performed:

```sh
python src/knowledge_validator.py "candidate.docx" --version 2.1 --records 32 --sources 15 --previous "approved.docx" --allow-change KN-002 --allow-change S15
```

The allowed-change identifiers are illustrative. Actual identifiers must reflect independently authorized additions, removals, or modifications.

Preservation verification compares parsed record and source content rather than formatting, revision history, or approval decisions. Both documents must conform to the supported repository schema.

## Automated Testing

The automated test suite uses fictional records and temporary documents to support repeatable testing without requiring access to the authoritative knowledge repository.

```sh
python -m pytest tests -v --cov=src --cov-branch --cov-report=term-missing
```

On Windows, an alternative command can be used to avoid cache directory permission issues:

```sh
python -m pytest tests -v --cov=src --cov-branch --cov-report=term-missing -o cache_dir="%TEMP%\krv_pytest_cache"
```

## Verified Test Results

Testing performed on December 16, 2026, produced the following results:

| Measurement | Result |
|---|---|
| Automated tests executed | 32 |
| Tests passed | 32 |
| Tests failed | 0 |
| Combined statement and branch coverage | 96% |
| Repository version validated | 2.1 |
| Knowledge records validated | 32 |
| Embedded sources validated | 15 |
| Executed repository validation checks passed | 8 |
| Executed repository validation checks failed | 0 |

Preservation verification was successfully tested using fictional test fixtures. Historical preservation between repository versions 2.0 and 2.1 has not been automatically verified.

## Exit Codes

- 0: All executed structural checks passed.
- 1: Structural validation findings detected.
- 2: Input or processing error.

## Limitations

The validator provides deterministic structural verification. It does not establish factual accuracy, human approval, repository synchronization, AI retrieval accuracy, or operational readiness.

The component is intended to supplement, rather than replace, human validation and established knowledge governance controls.
