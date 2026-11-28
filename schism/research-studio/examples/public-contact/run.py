#!/usr/bin/env python3
"""Run four public contact-bench cases, verify predictions, and reject changed output."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from manifest import ROOT, check_sources, digest, read_json, write_json

def main():
    if sys.version_info < (3, 12):
        raise SystemExit('This optional physics experiment requires Python 3.12 or newer; the reader uses its own requirement.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Fresh directory for the run, traces and verification receipts')
    parser.add_argument('--deps', type=Path, help='Existing package directory for an already qualified runtime; the default uses this Python environment')
    args = parser.parse_args()
    source = check_sources()
    if args.output:
        output = args.output.resolve()
        if output.exists():
            raise SystemExit('Output exists; use a fresh directory to preserve the recorded attempt.')
        output.mkdir(parents=True)
    else:
        output = Path(tempfile.mkdtemp(prefix='schism-contact-bench-'))
    write_json(output / 'source-check.json', source)
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    if args.deps:
        if not args.deps.is_dir():
            raise SystemExit('--deps must name an existing package directory')
        environment['PYTHONPATH'] = str(args.deps.resolve())
    commands = []
    def execute(script, *arguments):
        command = [sys.executable, '-B', str(ROOT / script), *map(str, arguments)]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8',
                                env=environment, cwd=ROOT, timeout=120)
        commands.append({'script': script, 'exit_code': result.returncode})
        if result.stdout:
            print(result.stdout.rstrip(), flush=True)
        if result.stderr:
            print(result.stderr.rstrip(), file=sys.stderr, flush=True)
        return result
    simulation = execute('simulate.py', '--out', output)
    (output / 'simulation.log').write_text(simulation.stdout + simulation.stderr, encoding='utf-8')
    if simulation.returncode:
        print('Install the pinned runtime in a virtual environment with: python -m pip install -r requirements.txt', file=sys.stderr)
        raise SystemExit(simulation.returncode)
    positive = execute('verify.py', '--out', output, '--report', output / 'verification.json')
    if positive.returncode:
        raise SystemExit(positive.returncode)
    verification = read_json(output / 'verification.json')
    with tempfile.TemporaryDirectory(prefix='schism-contact-negative-') as temp:
        changed = Path(temp)
        shutil.copytree(output, changed, dirs_exist_ok=True)
        results = read_json(changed / 'results.json')
        case = next(row for row in results['cases'] if row['world_variant'] == 'bench' and row['timestep_s'] == 0.001)
        before = case['balls'][0]['traj'][-1][2]
        case['balls'][0]['traj'][-1][2] = before + 0.02
        write_json(changed / 'results.json', results)
        # Refresh this copy's artifact digest deliberately: the scientific prediction must still reject it.
        attempt = read_json(changed / 'attempt.json')
        attempt['outputs']['results.json'] = {'sha256': digest(changed / 'results.json'), 'bytes': (changed / 'results.json').stat().st_size}
        write_json(changed / 'attempt.json', attempt)
        negative = execute('verify.py', '--out', changed, '--report', changed / 'negative-verification.json')
        negative_report = read_json(changed / 'negative-verification.json')
        failed = [row['name'] for row in negative_report['checks'] if not row['passed']]
        rejected_by_prediction = any(name.endswith(':rest-height') for name in failed)
        negative_record = {'schema': 'schism.contact-bench-negative-control/1',
                           'passed': negative.returncode == 1 and not negative_report['passed'] and rejected_by_prediction,
                           'mutation': {'case_id': case['id'], 'ball_id': case['balls'][0]['id'], 'frame': -1,
                                        'axis': 'z', 'before_m': before, 'after_m': before + 0.02},
                           'output_digest_rebound': True,
                           'reason': 'The copied artifact digest was updated to match the changed file; independent geometric predictions still had to reject the false rest height.',
                           'exit_code': negative.returncode, 'failed_checks': failed,
                           'changed_results_sha256': digest(changed / 'results.json'),
                           'verification': negative_report}
        write_json(output / 'negative-control.json', negative_record)
    check_sources()
    summary = {'schema': 'schism.contact-bench-run/1', 'passed': verification['passed'] and negative_record['passed'],
               'finished_utc': datetime.now(timezone.utc).isoformat(),
               'source_manifest_sha256': source['manifest_sha256'],
               'results_sha256': digest(output / 'results.json'),
               'verification_sha256': digest(output / 'verification.json'),
               'negative_control_sha256': digest(output / 'negative-control.json'),
               'simulation_cases': 4, 'distinct_initial_records': 9, 'object_trajectories': 36,
               'checks_passed': sum(row['passed'] for row in verification['checks']),
               'checks_total': len(verification['checks']), 'negative_control_rejected': negative_record['passed'],
               'commands': commands, 'counting': verification['counting'], 'scope': verification['scope']}
    write_json(output / 'run-summary.json', summary)
    print(json.dumps({'passed': summary['passed'], 'simulation_cases': 4, 'object_trajectories': 36,
                      'checks': summary['checks_total'], 'negative_control_rejected': negative_record['passed'],
                      'output': str(output)}, indent=2), flush=True)
    raise SystemExit(0 if summary['passed'] else 1)

if __name__ == '__main__':
    main()
