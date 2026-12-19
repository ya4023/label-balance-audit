import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from labelaudit.audit import audit_file
from labelaudit.cli import main
from labelaudit.model import AuditConfig


class AuditFileTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / 'train.jsonl'

    def write_rows(self, rows: list[dict[str, str]]) -> None:
        with self.path.open('w', encoding='utf-8') as handle:
            for row in rows:
                handle.write(json.dumps(row) + '\n')

    def test_reports_labels_below_minimum(self) -> None:
        self.write_rows([
            {'label': 'invoice', 'text': 'a'},
            {'label': 'invoice', 'text': 'b'},
            {'label': 'receipt', 'text': 'c'},
        ])
        report = audit_file(self.path, AuditConfig(min_count=2))
        self.assertEqual(report.label_counts, {'invoice': 2, 'receipt': 1})
        self.assertEqual(report.rare_labels, {'receipt': 1})
        self.assertFalse(report.ok)

    def test_reports_conflicting_duplicate_keys(self) -> None:
        self.write_rows([
            {'label': 'invoice', 'text': 'same text'},
            {'label': 'receipt', 'text': 'same text'},
            {'label': 'invoice', 'text': 'unique'},
        ])
        report = audit_file(self.path, AuditConfig(min_count=1))
        self.assertEqual(len(report.conflicts), 1)
        conflict = report.conflicts[0]
        self.assertEqual(conflict.key, 'same text')
        self.assertEqual(conflict.labels, ('invoice', 'receipt'))
        self.assertEqual(conflict.lines, (1, 2))

    def test_key_field_changes_duplicate_grouping(self) -> None:
        self.write_rows([
            {'label': 'invoice', 'text': 'same text', 'id': 'a'},
            {'label': 'receipt', 'text': 'same text', 'id': 'b'},
        ])
        report = audit_file(self.path, AuditConfig(min_count=1, key_field='id'))
        self.assertEqual(report.conflicts, [])

    def test_custom_key_field_must_be_present(self) -> None:
        self.write_rows([{'label': 'invoice', 'text': 'ok'}])
        report = audit_file(self.path, AuditConfig(min_count=1, key_field='id'))
        self.assertEqual(report.total_records, 0)
        self.assertEqual(report.issues[0].reason, 'missing or empty id')

    def test_malformed_rows_are_reported(self) -> None:
        self.path.write_text(
            '{"label": "invoice", "text": "ok"}\n'
            'not-json\n'
            '{"label": "receipt"}\n',
            encoding='utf-8',
        )
        report = audit_file(self.path, AuditConfig(min_count=1))
        self.assertEqual(report.total_records, 1)
        self.assertEqual([issue.line_no for issue in report.issues], [2, 3])
        self.assertFalse(report.ok)

    def test_cli_returns_findings_status(self) -> None:
        self.write_rows([{'label': 'rare', 'text': 'only one'}])
        output = StringIO()
        with redirect_stdout(output):
            code = main([str(self.path), '--min-count', '2'])
        self.assertEqual(code, 1)
        self.assertIn('status: findings', output.getvalue())

    def test_cli_json_mode_is_machine_readable(self) -> None:
        self.write_rows([{'label': 'common', 'text': 'one'}])
        output = StringIO()
        with redirect_stdout(output):
            code = main([str(self.path), '--min-count', '1', '--json'])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())['ok'])


if __name__ == '__main__':
    unittest.main()
