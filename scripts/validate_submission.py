import argparse
import json
import pathlib
import re
import sys

FORBIDDEN = [
    (re.compile(r'gh[pousr]_[A-Za-z0-9_]{20,}'), 'leaked GitHub token'),
    (re.compile(r'sk-[A-Za-z0-9]{20,}'), 'leaked API secret'),
    (re.compile(r'AIza[0-9A-Za-z_-]{30,}'), 'leaked Google API key'),
    (re.compile(r'<script\b', re.IGNORECASE), 'HTML script injection'),
    (re.compile(r'javascript:', re.IGNORECASE), 'javascript: URI'),
    (re.compile(r'https?://(?:bit\.ly|tinyurl\.com)/', re.IGNORECASE), 'URL shortener'),
]


def scan(path, text, errors):
    if len(text.encode('utf-8')) > 15360:
        errors.append(str(path) + ': file exceeds 15 KB')
    for rx, reason in FORBIDDEN:
        if rx.search(text):
            errors.append(str(path) + ': DLP block (' + reason + ')')


def validate_contributor(path, errors):
    raw = path.read_text(encoding='utf-8')
    scan(path, raw, errors)
    try:
        data = json.loads(raw)
    except Exception as exc:
        errors.append(str(path) + ': invalid JSON (' + str(exc) + ')')
        return
    if not isinstance(data, dict):
        errors.append(str(path) + ': root must be an object')
        return
    username = str(data.get('username', '')).strip()
    if not username:
        errors.append(str(path) + ': missing username')
    if path.stem.lower() != username.lower():
        errors.append(str(path) + ': filename must match username')
    badges = data.get('target_badges')
    if not isinstance(badges, list) or not badges:
        errors.append(str(path) + ': target_badges must be a non-empty list')


def validate_lesson(path, errors):
    raw = path.read_text(encoding='utf-8')
    scan(path, raw, errors)
    try:
        data = json.loads(raw)
    except Exception as exc:
        errors.append(str(path) + ': invalid JSON (' + str(exc) + ')')
        return
    if not isinstance(data, dict):
        errors.append(str(path) + ': root must be an object')
        return
    for field in ('id', 'author', 'title', 'category', 'language', 'problem', 'solution'):
        value = str(data.get(field, '')).strip()
        if not value:
            errors.append(str(path) + ': missing ' + field)
        elif field in ('title', 'problem', 'solution') and len(value) < 15:
            errors.append(str(path) + ': ' + field + ' needs >= 15 chars')
    author = str(data.get('author', '')).strip().lower()
    if author and not path.stem.lower().startswith(author + '-'):
        errors.append(str(path) + ': filename must start with author-')


def main() -> int:
    parser = argparse.ArgumentParser(description='Validate arena JSON submissions')
    parser.add_argument('files', nargs='*', help='specific files (default: all)')
    args = parser.parse_args()
    root = pathlib.Path('.')
    if args.files:
        targets = [pathlib.Path(f) for f in args.files]
    else:
        targets = sorted(root.glob('contributors/*.json')) + sorted(root.glob('lessons/community/*.json'))
    errors = []
    for p in targets:
        if not p.exists():
            continue
        if p.parts[:2] == ('contributors',):
            validate_contributor(p, errors)
        elif p.parts[:3] == ('lessons', 'community'):
            validate_lesson(p, errors)
    if errors:
        print('VALIDATION FAILED:')
        for e in errors:
            print(' -', e)
        return 1
    print('OK:', len(targets), 'file(s) passed schema & DLP validation')
    return 0

if __name__ == '__main__':
    sys.exit(main())
