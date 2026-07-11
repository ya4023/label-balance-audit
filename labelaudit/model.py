'''Data models shared by the audit loader and command line interface.'''
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AuditConfig:
    '''Configuration for one JSONL audit.'''

    min_count: int = 20
    label_field: str = 'label'
    text_field: str = 'text'
    key_field: str | None = None

    def validate(self) -> None:
        '''Raise ValueError when the configuration cannot be audited.'''
        if self.min_count < 1:
            raise ValueError('min_count must be at least 1')
        for name, value in (
            ('label_field', self.label_field),
            ('text_field', self.text_field),
        ):
            if not value.strip():
                raise ValueError(f'{name} must not be empty')
        if self.key_field is not None and not self.key_field.strip():
            raise ValueError('key_field must not be empty when provided')


@dataclass(frozen=True)
class Record:
    '''A valid JSONL row reduced to the fields used by the audit.'''

    line_no: int
    label: str
    key: str
    raw: dict[str, Any]


@dataclass(frozen=True)
class LineIssue:
    '''A malformed or incomplete row.'''

    line_no: int
    reason: str


@dataclass(frozen=True)
class Conflict:
    '''One duplicate key observed with more than one label.'''

    key: str
    labels: tuple[str, ...]
    lines: tuple[int, ...]


@dataclass
class AuditReport:
    '''Aggregated findings for one JSONL file.'''

    path: str
    total_records: int
    label_counts: dict[str, int]
    rare_labels: dict[str, int]
    conflicts: list[Conflict]
    issues: list[LineIssue]
    min_count: int

    @property
    def ok(self) -> bool:
        '''Return True when no rare label, conflict, or issue was found.'''
        return not self.rare_labels and not self.conflicts and not self.issues
