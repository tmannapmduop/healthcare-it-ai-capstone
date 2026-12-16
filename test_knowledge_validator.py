"""Isolated tests use fictional records; no private repository is required."""
from dataclasses import replace
from pathlib import Path
import sys

import pytest
from docx import Document

from src import knowledge_validator as kv


@pytest.fixture
def paragraphs():
    return [
        'Healthcare IT Knowledge Repository', 'Version 2.1 | Synthetic fixture',
        'Knowledge records KN-001 to KN-002', 'Record index',
        'KN-001–002: Example records.',
        'KN-001 | Example decision', 'Type: Decision | Status: Approved | Owner: Lead',
        'Example decision details.',
        'Source: S01 | Related: KN-002 | Classification: Synthetic / restricted prototype',
        'KN-002 | Example action', 'Type: Action | Status: Open | Owner: Analyst',
        'Example action details.',
        'Source: S01 | Related: KN-001 | Classification: Synthetic / restricted prototype',
        'Embedded source registry S01-S01', 'S01 | Example source', 'Example evidence.',
        'Persistence and verification control',
    ]


@pytest.fixture
def repo(paragraphs):
    return kv.parse_repository(paragraphs)


def test_valid_repository(repo):
    assert (repo.version, len(repo.records), len(repo.sources)) == ('2.1', 2, 1)
    results = kv.validate(repo, '2.1', 2, 1)
    assert all(not errors for errors in results.values())
    assert results['V09 Preservation'] is None


@pytest.mark.parametrize('section', ['Knowledge records KN-001 to KN-002',
    'Embedded source registry S01-S01', 'Persistence and verification control'])
def test_missing_section(paragraphs, section):
    with pytest.raises(ValueError, match='section markers'):
        kv.parse_repository([p for p in paragraphs if p != section])


def test_duplicate_section(paragraphs):
    with pytest.raises(ValueError):
        kv.parse_repository(paragraphs + ['Persistence and verification control'])


def test_unexpected_section_text():
    entries, errors = kv.parse_section(['stray text', 'KN-001 | A', 'details'])
    assert len(entries) == 1 and errors


@pytest.mark.parametrize('field,pattern,rule', [('records','KN-001','V03 Knowledge IDs'),
    ('sources','S01','V04 Source IDs')])
def test_duplicate_ids(repo, field, pattern, rule):
    entries = getattr(repo, field)
    result = kv.validate(replace(repo, **{field: entries + (entries[0],)}), '2.1')
    assert result[rule] == [f'Duplicate identifier: {pattern}']


@pytest.mark.parametrize('field,bad,rule', [('records','K1','V03 Knowledge IDs'),
    ('sources','SOURCE','V04 Source IDs')])
def test_malformed_ids(repo, field, bad, rule):
    entries = getattr(repo, field)
    updated = (replace(entries[0], identifier=bad),) + entries[1:]
    assert kv.validate(replace(repo, **{field: updated}), '2.1')[rule]


@pytest.mark.parametrize('field,value', [('Type',''),('Status',''),('Owner',''),
    ('Source',''),('Related',''),('Classification','')])
def test_required_fields(repo, field, value):
    entry = repo.records[0]
    body = tuple(' | '.join(f'{field}: {value}' if p.strip().startswith(field+':') else p.strip()
                            for p in line.split('|')) for line in entry.body)
    _, errors = kv.metadata(replace(entry, body=body))
    assert f'KN-001: missing {field}' in errors


def test_duplicate_metadata(repo):
    entry = repo.records[0]
    _, errors = kv.metadata(replace(entry, body=entry.body + ('Type: Action',)))
    assert any('duplicate metadata' in e for e in errors)


def test_missing_title_and_details(repo):
    entry = repo.records[0]
    _, errors = kv.metadata(replace(entry, title='', body=()))
    assert any('missing title or details' in e for e in errors)


def test_empty_source_body(repo):
    candidate = replace(repo, sources=(replace(repo.sources[0], body=()),))
    assert kv.validate(candidate, '2.1')['V05 Required fields']


@pytest.mark.parametrize('field,bad,rule', [('Source','S99','V06 Source references'),
    ('Related','KN-999','V07 Knowledge relationships')])
def test_unresolved_reference(repo, field, bad, rule):
    entry = repo.records[0]
    body = tuple(' | '.join(f'{field}: {bad}' if p.strip().startswith(field+':') else p.strip()
                            for p in line.split('|')) for line in entry.body)
    candidate = replace(repo, records=(replace(entry, body=body), repo.records[1]))
    assert any(bad in error for error in kv.validate(candidate, '2.1')[rule])


def test_counts_and_version(repo):
    result = kv.validate(repo, '3.0', 32, 15)
    for rule in ('V01 Record count','V02 Source count','V08 Expected version'):
        assert result[rule]


def test_empty_sections(repo):
    result = kv.validate(replace(repo, records=(), sources=()), '2.1')
    assert result['V01 Record count'] and result['V02 Source count']


def test_preservation_identical(repo):
    assert kv.preservation_errors(repo, repo) == []


def test_preservation_unapproved_change(repo):
    candidate = replace(repo, records=(replace(repo.records[0], title='Changed'), repo.records[1]))
    assert kv.validate(candidate, '2.1', previous=repo)['V09 Preservation'] == [
        'KN-001: unapproved addition, removal or content change']
    assert kv.preservation_errors(repo, candidate, ('KN-001',)) == []


def test_preservation_add_remove_and_source_change(repo):
    candidate = replace(repo, records=(repo.records[1], replace(repo.records[0], identifier='KN-003')),
                        sources=(replace(repo.sources[0], body=('Changed evidence',)),))
    errors = kv.preservation_errors(repo, candidate)
    assert {e.split(':')[0] for e in errors} == {'KN-001','KN-003','S01'}
    assert not kv.preservation_errors(repo, candidate, ('KN-001','KN-003','S01'))


def test_docx_roundtrip(paragraphs, tmp_path):
    path = tmp_path / 'fixture.docx'
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    doc.save(path)
    before = path.read_bytes()
    assert kv.load_repository(path) == kv.parse_repository(paragraphs)
    assert path.read_bytes() == before


@pytest.mark.parametrize('version,expected_exit', [('2.1',0),('9.9',1)])
def test_cli(paragraphs, tmp_path, monkeypatch, capsys, version, expected_exit):
    path = tmp_path / 'fixture.docx'
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    doc.save(path)
    monkeypatch.setattr(sys, 'argv', ['validator', str(path), '--version', version,
                                    '--previous', str(path)])
    assert kv.main() == expected_exit
    assert 'V09 Preservation: PASS' in capsys.readouterr().out


def test_cli_missing_file(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['validator', str(tmp_path/'missing.docx'), '--version','2.1'])
    assert kv.main() == 2
    assert 'V10 Input handling: FAIL' in capsys.readouterr().out


def test_cli_invalid_document(tmp_path, monkeypatch, capsys):
    path = tmp_path / 'bad.docx'
    path.write_text('not a Word file')
    monkeypatch.setattr(sys, 'argv', ['validator', str(path), '--version','2.1'])
    assert kv.main() == 2
    assert 'V10 Input handling: FAIL' in capsys.readouterr().out


def test_prose_pipe_is_not_record_heading(paragraphs):
    """A free-text detail may contain a pipe; only a heading has a single ID token."""
    paragraphs[7] = 'Example decision details with a pipe | followed by context.'
    parsed = kv.parse_repository(paragraphs)
    assert len(parsed.records) == 2
    assert paragraphs[7] in parsed.records[0].body
    assert not kv.validate(parsed, '2.1', 2, 1)['V03 Knowledge IDs']
