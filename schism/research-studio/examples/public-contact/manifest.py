#!/usr/bin/env python3
"""Create or check this experiment's explicit local source manifest."""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parent
FILES = ('scene.json', 'experiment.json', 'lineage.json', 'requirements.txt',
         'engine/physics_v33.py', 'run.py', 'simulate.py', 'verify.py', 'manifest.py', 'README.md')

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'),
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON value: ' + value)))

def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')

def check_sources(root=ROOT):
    manifest_path = root / 'SOURCE-MANIFEST.json'
    document = read_json(manifest_path)
    if document.get('schema') != 'schism.contact-bench-source/1' or set(document['files']) != set(FILES):
        raise ValueError('Source manifest does not declare this exact experiment')
    checks = []
    for name, declared in document['files'].items():
        path = root / name
        raw = path.read_bytes()
        matched = len(raw) == declared['bytes'] and hashlib.sha256(raw).hexdigest() == declared['sha256']
        checks.append({'name': name, 'passed': matched, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)})
    if any(not row['passed'] for row in checks):
        raise ValueError('Source identity differs: ' + ', '.join(row['name'] for row in checks if not row['passed']))
    return {'manifest_sha256': digest(manifest_path), 'checks': checks}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Explicitly record the current local source as a new experiment revision')
    args = parser.parse_args()
    if args.write:
        document = {'schema': 'schism.contact-bench-source/1',
                    'files': {name: {'sha256': digest(ROOT / name), 'bytes': (ROOT / name).stat().st_size} for name in FILES}}
        write_json(ROOT / 'SOURCE-MANIFEST.json', document)
    print(json.dumps(check_sources(), indent=2))

if __name__ == '__main__':
    main()
