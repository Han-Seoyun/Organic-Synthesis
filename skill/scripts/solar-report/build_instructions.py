"""Build explicit common + course instruction bundles without API calls."""
import argparse
import hashlib
import json
from pathlib import Path

COMMON_DOCS = (
    'SKILL.md', 'references/scientific-evidence.md', 'references/report-format.md',
    'references/scientific-writing.md', 'references/visualization.md',
    'references/upstream-adaptation.md', 'references/reproduction.md',
    'references/source-adaptation.md',
)
PROFILES = {
    'organic-synthesis': ('solar-organic-synthesis-report', (
        'SKILL.md', 'references/synthesis-report.md', 'references/models.md',
        'references/target-workflow.md', 'references/figure-replay.md', 'references/layout.md')),

}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_bundle(course, *, skills_root=None):
    if course not in PROFILES:
        raise ValueError(f'Unknown course: {course}')
    root = (Path(skills_root) if skills_root else Path(__file__).resolve().parents[2]).resolve()
    profile_name, course_docs = PROFILES[course]
    def document(folder, name):
        if name in ('references/layout.md', 'references/report-format.md'):
            return root / 'assets' / Path(name).name
        return root / 'references' / folder / name
    document_paths = [document('solar-report', name) for name in COMMON_DOCS]
    document_paths += [document(profile_name, name) for name in course_docs]
    instructions, hashes = [], {}
    for path in document_paths:
        if not path.resolve().is_relative_to(root) or not path.is_file():
            raise ValueError(f'Missing or invalid instruction file: {path}')
        relative = path.relative_to(root).as_posix()
        hashes[relative] = digest(path)
        instructions.append(f'FILE: {relative}\n{path.read_text(encoding="utf-8")}')
    resources = [root / 'SKILL.md']
    for folder in ('scripts', 'assets', 'references'):
        resources.extend(sorted((root / folder).rglob('*')))
    for path in resources:
        if not path.is_file() or '__pycache__' in path.parts or path.name.startswith('.'):
            continue
        name = path.relative_to(root).as_posix()
        if name.startswith('references/lidocaine/bonus/harness/outputs/'):
            continue  # Ignored scratch CLI transcripts. W13, paper and live experiment records stay frozen.
        if name == 'references/lidocaine/solar-bundle-live.json':
            continue  # The bundle cannot hash itself.
        if not path.resolve().is_relative_to(root):
            raise ValueError(path)
        # The only file outside the Git byte-preserved subdirectories.
        hashes[name] = (hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                        if name == 'SKILL.md' else digest(path))
    return {'schema_version': 1, 'course': course,
            'instructions': '\n\n'.join(instructions), 'hashes': hashes,
            'instruction_files': [p.relative_to(root).as_posix() for p in document_paths]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--course', required=True, choices=PROFILES)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    try:
        result = build_bundle(args.course)
    except ValueError as error:
        parser.error(str(error))
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as output:
            output.write(payload)
        print(args.output.resolve())
    else:
        print(payload)


if __name__ == '__main__':
    main()
