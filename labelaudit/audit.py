'''Load JSONL rows and aggregate label balance findings.'''
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .model import AuditConfig, AuditReport, Conflict, LineIssue, Record


def load_records(path: Path, config: AuditConfig) -> tuple[list[Record], list[LineIssue]]:
    '''Read non-empty JSONL rows and collect malformed line reports.'''
    records: list[Record] = []
    issues: list[LineIssue] = []
    with path.open('r', encoding='utf-8') as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                payload = json.loads(stripped)
            except json.JSONDecodeError as exc:
                issues.append(LineIssue(line_no, f'invalid JSON: {exc.msg}'))
                continue
            if not isinstance(payload, dict):
                issues.append(LineIssue(line_no, 'row is not a JSON object'))
                continue

            label = payload.get(config.label_field)
            if not isinstance(label, str) or not label.strip():
                issues.append(LineIssue(line_no, f'missing or empty {config.label_field}'))
                continue

            key_field = config.key_field or config.text_field
            key = payload.get(key_field)
            if not isinstance(key, str) or not key.strip():
                issues.append(LineIssue(line_no, f'missing or empty {key_field}'))
                continue

            records.append(
                Record(
                    line_no=line_no,
                    label=label.strip(),
                    key=key.strip(),
                    raw=payload,
                )
            )
    return records, issues


def build_report(
    path: Path,
    config: AuditConfig,
    records: list[Record],
    issues: list[LineIssue],
) -> AuditReport:
    '''Aggregate label counts and conflicting duplicate keys.'''
    counts: defaultdict[str, int] = defaultdict(int)
    grouped: defaultdict[str, defaultdict[str, list[int]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for record in records:
        counts[record.label] += 1
        grouped[record.key][record.label].append(record.line_no)

    rare_labels = {
        label: count
        for label, count in sorted(counts.items())
        if count < config.min_count
    }
    conflicts: list[Conflict] = []
    for key, label_lines in sorted(grouped.items()):
        if len(label_lines) < 2:
            continue
        lines = tuple(
            sorted(line for line_numbers in label_lines.values() for line in line_numbers)
        )
        conflicts.append(
            Conflict(key=key, labels=tuple(sorted(label_lines)), lines=lines)
        )

    return AuditReport(
        path=str(path),
        total_records=len(records),
        label_counts=dict(sorted(counts.items())),
        rare_labels=rare_labels,
        conflicts=conflicts,
        issues=issues,
        min_count=config.min_count,
    )


def audit_file(path: Path, config: AuditConfig) -> AuditReport:
    '''Validate configuration, load a JSONL file, and return its report.'''
    config.validate()
    records, issues = load_records(path, config)
    return build_report(path, config, records, issues)
