'''Command line interface for label balance audits.'''
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import audit_file
from .model import AuditConfig, AuditReport


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='labelaudit',
        description='Audit JSONL classification labels for rare classes and conflicts.',
    )
    parser.add_argument('jsonl', type=Path, help='JSONL file to inspect')
    parser.add_argument('--min-count', type=int, default=20)
    parser.add_argument('--label-field', default='label')
    parser.add_argument('--text-field', default='text')
    parser.add_argument('--key-field', default=None)
    parser.add_argument('--json', action='store_true', dest='as_json')
    return parser


def report_dict(report: AuditReport) -> dict[str, object]:
    '''Convert a report into JSON-serializable data.'''
    return {
        'path': report.path,
        'records': report.total_records,
        'min_count': report.min_count,
        'labels': report.label_counts,
        'rare_labels': report.rare_labels,
        'conflicts': [
            {'key': conflict.key, 'labels': list(conflict.labels), 'lines': list(conflict.lines)}
            for conflict in report.conflicts
        ],
        'issues': [
            {'line': issue.line_no, 'reason': issue.reason} for issue in report.issues
        ],
        'ok': report.ok,
    }


def format_text(report: AuditReport) -> str:
    '''Render a compact report for terminal use.'''
    lines = [
        f'records: {report.total_records}',
        f'labels: {len(report.label_counts)}',
        f'min count: {report.min_count}',
    ]
    if report.rare_labels:
        lines.append('rare labels:')
        for label, count in report.rare_labels.items():
            lines.append(f'  {label}  {count}')
    else:
        lines.append('rare labels: none')

    if report.conflicts:
        lines.append(f'conflicting duplicates: {len(report.conflicts)}')
        for conflict in report.conflicts:
            lines.append(f'  key={conflict.key!r}')
            lines.append(
                '    labels='
                + ', '.join(conflict.labels)
                + ' lines='
                + ', '.join(str(line) for line in conflict.lines)
            )
    else:
        lines.append('conflicting duplicates: none')

    if report.issues:
        lines.append(f'invalid lines: {len(report.issues)}')
        for issue in report.issues[:10]:
            lines.append(f'  line {issue.line_no}: {issue.reason}')
        remaining = len(report.issues) - 10
        if remaining > 0:
            lines.append(f'  ... {remaining} more')
    else:
        lines.append('invalid lines: 0')

    lines.append('status: ok' if report.ok else 'status: findings')
    return '\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    '''Run the audit and return a shell-friendly exit code.'''
    args = build_parser().parse_args(argv)
    config = AuditConfig(
        min_count=args.min_count,
        label_field=args.label_field,
        text_field=args.text_field,
        key_field=args.key_field,
    )
    try:
        report = audit_file(args.jsonl, config)
    except (OSError, ValueError) as exc:
        print(f'labelaudit: {exc}', file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(report_dict(report), indent=2))
    else:
        print(format_text(report))
    return 0 if report.ok else 1
