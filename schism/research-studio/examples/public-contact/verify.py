#!/usr/bin/env python3
"""Check output identity and independent analytic contact/free-fall predictions."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import math
import os

from manifest import ROOT, check_sources, digest, read_json, write_json

def verify(out):
    source = check_sources()
    scene, plan = read_json(ROOT / 'scene.json'), read_json(ROOT / 'experiment.json')
    attempt, results = read_json(out / 'attempt.json'), read_json(out / 'results.json')
    checks, metrics = [], []
    def check(name, passed, detail=None):
        checks.append({'name': name, 'passed': bool(passed), 'detail': detail})
    check('source-manifest-bound', attempt['source_manifest_sha256'] == source['manifest_sha256'] == results['source_manifest_sha256'])
    check('attempt-completed', attempt['state'] == 'simulation_completed')
    check('simulation-attribution', attempt['new_simulation'] is True and attempt['cases_completed'] == 4)
    expected_case_keys = {(variant, dt) for variant in plan['world_variants'] for dt in plan['timesteps_s']}
    expected_output_names = {'results.json'}
    for variant, dt in expected_case_keys:
        case_id = variant + '-dt-' + format(dt, '.4f')
        expected_output_names.update({'model-' + case_id + '.xml', 'replay-' + case_id + '.json'})
    check('output-set', set(attempt['outputs']) == expected_output_names)
    for name in sorted(expected_output_names):
        declared = attempt['outputs'].get(name, {})
        path = out / name
        check('output-identity:' + name, path.exists() and digest(path) == declared.get('sha256') and path.stat().st_size == declared.get('bytes'))
    cases = {(case['world_variant'], case['timestep_s']): case for case in results['cases']}
    check('case-matrix', len(results['cases']) == len(cases) == 4 and set(cases) == expected_case_keys)
    check('units', results['units'] == {'position': 'm', 'time': 's', 'mass': 'kg'})
    tolerance = plan['acceptance']
    expected_ids = [ball['id'] for ball in scene['balls']]
    expected_frames = int(round(plan['duration_s'] * plan['fps'])) + 1
    free_fall_errors = {}
    rest_positions = {}
    shape_failed = False
    for key in sorted(expected_case_keys):
        if key not in cases:
            shape_failed = True
            continue
        variant, dt = key
        case = cases[key]
        prefix = case['id'] + ':'
        check(prefix + 'sample-grid', case['frames'] == expected_frames and case['fps'] == plan['fps'] and
              case['steps'] == int(round(plan['duration_s'] / dt)) and len(case['frame_times_s']) == expected_frames and
              all(abs(t - index / plan['fps']) < 1e-12 for index, t in enumerate(case['frame_times_s'])))
        check(prefix + 'ball-identities', [ball['id'] for ball in case['balls']] == expected_ids)
        shape_ok = len(case['balls']) == len(scene['balls']) and all(
            len(ball.get(field, [])) == expected_frames and all(
                isinstance(vector, list) and len(vector) == 3 and all(type(value) in (int, float) and math.isfinite(value) for value in vector)
                for vector in ball[field]) for ball in case['balls'] for field in ('traj', 'velocity'))
        check(prefix + 'finite-state-shape', shape_ok)
        if not shape_ok:
            shape_failed = True
            continue
        replay = read_json(out / ('replay-' + case['id'] + '.json'))
        check(prefix + 'replay-preserves-trajectories', replay['balls'] == [{field: ball[field] for field in ('id', 'r', 'traj')} for ball in case['balls']] and
              replay['frames'] == expected_frames and replay['fps'] == plan['fps'])
        t = plan['free_fall_check_s']
        early = int(round(t * plan['fps']))
        rest_start = int(round((plan['duration_s'] - plan['rest_window_s']) * plan['fps']))
        g = plan['gravity_m_s2']
        free_errors, rest_errors, speeds, drifts, stationarity = [], [], [], [], []
        for declared, ball in zip(scene['balls'], case['balls']):
            start, radius = declared['start_m'], declared['r_m']
            check(prefix + 'initial-state:' + declared['id'], ball['start'] == start and ball['r'] == radius and
                  ball['traj'][0] == start and ball['velocity'][0] == [0.0, 0.0, 0.0])
            support = scene['floor_z_m']
            if variant == 'bench':
                for box in scene['platforms']:
                    lo, hi = box['min_m'], box['max_m']
                    # The full projected sphere footprint must lie on a flat support.
                    if lo[0] + radius <= start[0] <= hi[0] - radius and lo[1] + radius <= start[1] <= hi[1] - radius:
                        support = max(support, hi[2])
            predicted_early_z = start[2] - 0.5 * g * t * t
            check(prefix + 'free-fall-precontact:' + declared['id'], predicted_early_z - radius > support + g * t * dt)
            free_errors.append(abs(ball['traj'][early][2] - predicted_early_z))
            check(prefix + 'free-fall-velocity:' + declared['id'], abs(ball['velocity'][early][2] + g * t) <= tolerance['free_fall_velocity_error_m_s'])
            rest_errors.append(abs(ball['traj'][-1][2] - (support + radius)))
            speeds.append(math.sqrt(sum(value * value for value in ball['velocity'][-1])))
            drifts.append(max(math.hypot(position[0] - start[0], position[1] - start[1]) for position in ball['traj']))
            stationarity.append(max(math.dist(position, ball['traj'][-1]) for position in ball['traj'][rest_start:]))
        check(prefix + 'free-fall-position', max(free_errors) <= g * t * dt + 1e-9, {'max_error_m': max(free_errors), 'bound_m': g * t * dt + 1e-9})
        check(prefix + 'rest-height', max(rest_errors) <= tolerance['rest_height_error_m'], {'max_error_m': max(rest_errors), 'bound_m': tolerance['rest_height_error_m']})
        check(prefix + 'settled-speed', max(speeds) <= tolerance['settled_speed_m_s'], {'max_m_s': max(speeds)})
        check(prefix + 'rest-window', max(stationarity) <= tolerance['rest_window_displacement_m'], {'max_displacement_m': max(stationarity)})
        check(prefix + 'horizontal-drift', max(drifts) <= tolerance['horizontal_drift_m'], {'max_drift_m': max(drifts)})
        free_fall_errors[key] = max(free_errors)
        rest_positions[key] = [ball['traj'][-1][2] for ball in case['balls']]
        metrics.append({'case_id': case['id'], 'free_fall_error_m': max(free_errors), 'rest_height_error_m': max(rest_errors),
                        'final_speed_max_m_s': max(speeds), 'horizontal_drift_max_m': max(drifts),
                        'rest_window_displacement_max_m': max(stationarity)})
    if not shape_failed:
        coarse, fine = max(plan['timesteps_s']), min(plan['timesteps_s'])
        for variant in plan['world_variants']:
            check(variant + ':half-step-free-fall-convergence', free_fall_errors[(variant, fine)] <=
                  tolerance['half_step_error_ratio_max'] * free_fall_errors[(variant, coarse)] + 1e-9,
                  {'coarse_error_m': free_fall_errors[(variant, coarse)], 'fine_error_m': free_fall_errors[(variant, fine)]})
            delta = max(abs(a - b) for a, b in zip(rest_positions[(variant, coarse)], rest_positions[(variant, fine)]))
            check(variant + ':half-step-rest-agreement', delta <= tolerance['half_step_rest_difference_m'], {'max_difference_m': delta})
        for dt in plan['timesteps_s']:
            expected_deltas = []
            for ball in scene['balls']:
                x, y, _ = ball['start_m']
                tops = [box['max_m'][2] for box in scene['platforms'] if box['min_m'][0] < x < box['max_m'][0] and box['min_m'][1] < y < box['max_m'][1]]
                expected_deltas.append(max([scene['floor_z_m'], *tops]) - scene['floor_z_m'])
            errors = [abs(bench - floor - expected_delta) for bench, floor, expected_delta in
                      zip(rest_positions[('bench', dt)], rest_positions[('floor', dt)], expected_deltas)]
            check('geometry-effect-dt-' + str(dt), max(errors) <= tolerance['geometry_height_difference_error_m'],
                  {'max_error_m': max(errors), 'expected_height_changes_m': expected_deltas})
    return {'schema': 'schism.contact-bench-verification/1', 'passed': all(row['passed'] for row in checks),
            'verified_utc': datetime.now(timezone.utc).isoformat(), 'verifier_pid': os.getpid(),
            'source_manifest_sha256': source['manifest_sha256'], 'results_sha256': digest(out / 'results.json'),
            'attempt_sha256': digest(out / 'attempt.json'), 'checks': checks, 'metrics': metrics,
            'counting': plan['counting'], 'scope': plan['scope'],
            'method': 'A separate standard-library process checks artifacts and derives free-fall, flat-support height and geometry-change predictions directly from the included scene and declared plan. It imports no simulator.'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        raise SystemExit('Report already exists; choose a new report path.')
    result = verify(args.out.resolve())
    write_json(args.report, result)
    print(__import__('json').dumps({'passed': result['passed'], 'checks': len(result['checks']),
                                  'failed': [row['name'] for row in result['checks'] if not row['passed']]}), flush=True)
    raise SystemExit(0 if result['passed'] else 1)

if __name__ == '__main__':
    main()
