"""Read-only structural verification of the capstone's DOCX repository."""
import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
from docx import Document


@dataclass(frozen=True)
class Entry:
    identifier: str
    title: str
    body: tuple[str, ...]


@dataclass(frozen=True)
class Repository:
    version: str
    records: tuple[Entry, ...]
    sources: tuple[Entry, ...]
    parse_errors: tuple[str, ...] = ()


def parse_section(lines):
    """Parse pipe-delimited headings and their paragraph bodies."""
    entries, errors = [], []
    identifier = title = None
    body = []
    for line in lines:
        if re.match(r'^\S+\s*\|', line) and not line.startswith(('Type:', 'Source:')):
            if identifier is not None:
                entries.append(Entry(identifier, title, tuple(body)))
            identifier, title = (s.strip() for s in line.split('|', 1))
            body = []
        elif identifier is None:
            errors.append('Unexpected text before entry heading')
        else:
            body.append(line)
    if identifier is not None:
        entries.append(Entry(identifier, title, tuple(body)))
    return tuple(entries), tuple(errors)


def parse_repository(paragraphs):
    lines = [s.strip() for s in paragraphs if s.strip()]
    version = re.fullmatch(r'Version (\d+\.\d+)\s*\|.*', lines[1]) if len(lines) > 1 else None
    start = [i for i, s in enumerate(lines) if re.fullmatch(r'Knowledge records KN-\d+ to KN-\d+', s)]
    split = [i for i, s in enumerate(lines) if re.fullmatch(r'Embedded source registry S\d+-S\d+', s)]
    end = [i for i, s in enumerate(lines) if s == 'Persistence and verification control']
    if not (len(start) == len(split) == len(end) == 1 and start[0] < split[0] < end[0]):
        raise ValueError('Missing, duplicated or unordered repository section markers')
    knowledge = lines[start[0]+1:split[0]]
    # The index is descriptive, not a set of records.
    if knowledge and knowledge[0] == 'Record index':
        knowledge = knowledge[1:]
        while knowledge and re.fullmatch(r'KN-\d+[–-]\d+:.*', knowledge[0]):
            knowledge.pop(0)
    records, e1 = parse_section(knowledge)
    sources, e2 = parse_section(lines[split[0]+1:end[0]])
    return Repository(version.group(1) if version else '', records, sources, e1 + e2)


def load_repository(path):
    """Load a local DOCX without saving or altering it."""
    return parse_repository(p.text for p in Document(path).paragraphs)


def identifier_errors(entries, pattern):
    counts = Counter(e.identifier for e in entries)
    return [f'Invalid identifier: {key!r}' for key in counts if not re.fullmatch(pattern, key)] + [
        f'Duplicate identifier: {key}' for key, count in counts.items() if count > 1]


def metadata(entry):
    fields, errors, details = {}, [], []
    for line in entry.body:
        if line.startswith(('Type:', 'Source:')):
            for part in line.split('|'):
                key, sep, value = part.strip().partition(':')
                if not sep or key in fields:
                    errors.append(f'{entry.identifier}: invalid or duplicate metadata field {key!r}')
                else:
                    fields[key] = value.strip()
        else:
            details.append(line)
    for key in ('Type', 'Status', 'Owner', 'Source', 'Related', 'Classification'):
        if not fields.get(key):
            errors.append(f'{entry.identifier}: missing {key}')
    if not entry.title or not details:
        errors.append(f'{entry.identifier}: missing title or details')
    return fields, errors


def reference_errors(entry, field, value, valid_ids):
    if not value:
        return [f'{entry.identifier}: missing {field} references']
    return [f'{entry.identifier}: unresolved {field} reference {ref!r}'
            for ref in (s.strip() for s in value.split(',')) if ref not in valid_ids]


def preservation_errors(previous, candidate, allowed_changes=()):
    """Compare parsed content, not formatting; allow only explicitly listed changes/additions."""
    old = {e.identifier: e for e in previous.records + previous.sources}
    new = {e.identifier: e for e in candidate.records + candidate.sources}
    allowed = set(allowed_changes)
    return [f'{key}: unapproved addition, removal or content change'
            for key in sorted(old.keys() | new.keys()) if key not in allowed and old.get(key) != new.get(key)]


def validate(repo, expected_version, expected_records=None, expected_sources=None,
             previous=None, allowed_changes=()):
    """Return rule results; None indicates a comparison not performed."""
    result = {
        'V01 Record count': [] if repo.records and (expected_records is None or len(repo.records) == expected_records) else ['Unexpected or empty record count'],
        'V02 Source count': [] if repo.sources and (expected_sources is None or len(repo.sources) == expected_sources) else ['Unexpected or empty source count'],
        'V03 Knowledge IDs': identifier_errors(repo.records, r'KN-\d{3}'),
        'V04 Source IDs': identifier_errors(repo.sources, r'S\d{2}'),
        'V05 Required fields': list(repo.parse_errors),
        'V06 Source references': [],
        'V07 Knowledge relationships': [],
        'V08 Expected version': [] if repo.version == expected_version and re.fullmatch(r'\d+\.\d+', repo.version) else [f'Expected {expected_version}; found {repo.version or "missing"}'],
        'V09 Preservation': None if previous is None else preservation_errors(previous, repo, allowed_changes),
    }
    ids = {e.identifier for e in repo.records}
    source_ids = {e.identifier for e in repo.sources}
    for entry in repo.records:
        fields, errors = metadata(entry)
        result['V05 Required fields'].extend(errors)
        result['V06 Source references'].extend(reference_errors(entry, 'Source', fields.get('Source'), source_ids))
        result['V07 Knowledge relationships'].extend(reference_errors(entry, 'Related', fields.get('Related'), ids))
    for source in repo.sources:
        if not source.title or not source.body:
            result['V05 Required fields'].append(f'{source.identifier}: missing title or source details')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document', type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--records', type=int)
    parser.add_argument('--sources', type=int)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--allow-change', action='append', default=[])
    args = parser.parse_args()
    try:
        repo = load_repository(args.document)
        previous = load_repository(args.previous) if args.previous else None
        results = validate(repo, args.version, args.records, args.sources, previous, args.allow_change)
    except Exception as exc:
        print(f'V10 Input handling: FAIL - {type(exc).__name__}: {exc}')
        return 2
    print('Knowledge Repository Validator | read-only structural checks')
    print(f'Input: {args.document.name}')
    print(f'Document version: {repo.version}; records: {len(repo.records)}; sources: {len(repo.sources)}')
    for rule, errors in results.items():
        print(f'{rule}: ' + ('NOT RUN (no previous baseline)' if errors is None else 'FAIL' if errors else 'PASS'))
        for error in errors or []:
            print(f'  - {error}')
    failed = sum(bool(errors) for errors in results.values())
    print(f'Executed checks: {sum(e is not None for e in results.values())}; failed checks: {failed}')
    print('Human approval, factual accuracy and OneDrive currency are NOT established by this check.')
    return int(failed > 0)


if __name__ == '__main__':
    raise SystemExit(main())
