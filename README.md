# label-balance-audit

`labelaudit` audits JSONL classification data before a training run. It checks label frequencies against `--min-count`, reports malformed rows, and flags duplicate inputs whose labels disagree. The package uses only the Python standard library and produces the same report for the same input and flags.

## Quick start

```
python -m labelaudit.cli train.jsonl --min-count 20
```

A small dataset can produce:

```
records: 1204
labels: 8
min count: 20
rare labels:
  invoice_ocr  12
  handwritten_form  4
conflicting duplicates: 1
  key='invoice total is due'
    labels=invoice, receipt lines=18, 44
invalid lines: 0
status: findings
```

Exit status is `0` when no findings are present and `1` when rare labels, conflicting duplicates, or invalid rows are found. A usage or file error returns `2`.

## What it checks

The auditor treats each non-empty line as one JSON object. The `label` and `text` fields must contain non-empty strings. Duplicate detection groups rows by `text` unless `--key-field` names another string field, such as an annotation id.

- Label counts below the threshold are listed as rare.
- A key mapped to two or more labels is a conflicting duplicate.
- Invalid JSON, non-object rows, and missing fields are reported with line numbers.
- Blank lines are ignored.
- The report is ordered by label and key for reproducible diffs.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `--min-count` | `20` | Minimum acceptable count for a label |
| `--label-field` | `label` | Field holding the class label |
| `--text-field` | `text` | Field used as the duplicate key |
| `--key-field` | unset | Explicit field for duplicate grouping |
| `--json` | off | Emit a machine-readable report |

When `--key-field` is unset, the text field is also the grouping key. Use an explicit key when the same input text can legitimately appear under several classes, or when you want to audit a stable annotation identifier.

## JSON output

`--json` writes a single object with `records`, `labels`, `rare_labels`, `conflicts`, `issues`, and `ok`. Conflict entries include the grouping key, the observed labels, and the source line numbers.

## Development

Run the test suite from the repository root:

```
python -m unittest discover -s tests
```

The implementation lives in `labelaudit/`: dataclasses in `model.py`, loading and aggregation in `audit.py`, and argument handling in `cli.py`. Tests use temporary JSONL files and do not require network access.

## Limitations

The audit holds records in memory, so very large files should be sampled or split before inspection. It does not normalize labels, resolve conflicts, or infer near-duplicate text. License: MIT.
