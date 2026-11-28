#!/usr/bin/env python3
"""Advance the authored contact bench with the unchanged Cantos model builder."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import importlib.metadata
import json
import os
import platform
import sys
import time

from manifest import ROOT, check_sources, digest, read_json, write_json

def now():
    return datetime.now(timezone.utc).isoformat()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    attempt_path = out / 'attempt.json'
    if attempt_path.exists():
        raise SystemExit('Attempt already exists; choose a fresh output directory.')
    source = check_sources()
    attempt = {'schema': 'schism.contact-bench-attempt/1', 'state': 'preflight',
               'started_utc': now(), 'source_manifest_sha256': source['manifest_sha256'],
               'simulation_pid': os.getpid(), 'new_simulation': True, 'cases_completed': 0,
               'runtime': {'python': platform.python_version(), 'system': platform.system(), 'machine': platform.machine()},
               'outputs': {}}
    write_json(attempt_path, attempt)
    started = time.perf_counter()
    try:
        required = {'numpy': '2.3.5', 'scipy': '1.18.1', 'mujoco-core': '4.0.1'}
        observed = {name: importlib.metadata.version(name) for name in required}
        attempt['runtime']['packages'] = observed
        if observed != required:
            raise RuntimeError('Package versions differ from requirements.txt: ' + json.dumps(observed))
        import numpy as np
        import mujoco
        sys.path.insert(0, str(ROOT / 'engine'))
        import physics_v33 as physics
        scene, plan = read_json(ROOT / 'scene.json'), read_json(ROOT / 'experiment.json')
        lineage = read_json(ROOT / 'lineage.json')
        if digest(ROOT / 'engine/physics_v33.py') != lineage['included_program_sha256']:
            raise RuntimeError('Retained model-builder lineage differs')
        starts = [tuple(float(v) for v in ball['start_m']) for ball in scene['balls']]
        radii = [float(ball['r_m']) for ball in scene['balls']]
        attempt.update(state='running', engine_version=mujoco.__version__, renderer='none', gpu_used=False)
        write_json(attempt_path, attempt)
        cases = []
        outputs = []
        for variant in plan['world_variants']:
            world = physics.plane_xml(scene['floor_z_m'])
            if variant == 'bench':
                world += ''.join(physics.box_xml(box['min_m'], box['max_m']) for box in scene['platforms'])
            elif variant != 'floor':
                raise ValueError('Unknown authored world variant: ' + variant)
            physics._W['public-contact-bench'] = (world, '', None)
            for timestep in plan['timesteps_s']:
                case_started = time.perf_counter()
                case_id = variant + '-dt-' + format(timestep, '.4f')
                model = physics.build_model('public-contact-bench', starts, radii, float(timestep))
                data = mujoco.MjData(model)
                if float(model.opt.timestep) != timestep or list(model.opt.gravity) != [0.0, 0.0, -plan['gravity_m_s2']]:
                    raise ValueError('Model options differ from the declared experiment')
                nsteps = int(round(plan['duration_s'] / timestep))
                interval = int(round(1.0 / plan['fps'] / timestep))
                if abs(interval * timestep - 1.0 / plan['fps']) > 1e-12 or nsteps % interval:
                    raise ValueError('Recorded sampling grid must align exactly with integration steps')
                positions = [data.qpos.reshape(-1, 7)[:, :3].copy()]
                velocities = [data.qvel.reshape(-1, 6)[:, :3].copy()]
                frame_times = [0.0]
                for step in range(1, nsteps + 1):
                    mujoco.mj_step(model, data)
                    if step % interval == 0:
                        positions.append(data.qpos.reshape(-1, 7)[:, :3].copy())
                        velocities.append(data.qvel.reshape(-1, 6)[:, :3].copy())
                        frame_times.append(step * timestep)
                traj, velocity = np.stack(positions, axis=1), np.stack(velocities, axis=1)
                case = {'id': case_id, 'world_variant': variant, 'timestep_s': timestep,
                        'steps': nsteps, 'duration_s': plan['duration_s'], 'frames': len(frame_times),
                        'fps': plan['fps'], 'frame_times_s': frame_times,
                        'balls': [{'id': ball['id'], 'r': ball['r_m'], 'start': ball['start_m'],
                                   'traj': traj[index].tolist(), 'velocity': velocity[index].tolist()}
                                  for index, ball in enumerate(scene['balls'])]}
                cases.append(case)
                model_file = 'model-' + case_id + '.xml'
                mujoco.mj_saveLastXML(str(out / model_file), model)
                replay_file = 'replay-' + case_id + '.json'
                replay = {'schema': 'schism.contact-bench-replay/1', 'case_id': case_id,
                          'units': 'm', 'frames': len(frame_times), 'fps': plan['fps'],
                          'frame_times_s': frame_times, 'duration_s': plan['duration_s'],
                          'balls': [{key: ball[key] for key in ('id', 'r', 'traj')} for ball in case['balls']],
                          'scene': {'floor_z_m': scene['floor_z_m'],
                                    'platforms': scene['platforms'] if variant == 'bench' else [],
                                    'units': scene['units']}}
                write_json(out / replay_file, replay)
                outputs.extend([model_file, replay_file])
                attempt['cases_completed'] = len(cases)
                attempt.setdefault('case_timings', []).append({'case_id': case_id,
                    'elapsed_s': time.perf_counter() - case_started,
                    'scope': 'Model construction, CPU integration, trajectory recording and case artifact serialization'})
                write_json(attempt_path, attempt)
                print(json.dumps({'case': case_id, 'steps': nsteps, 'balls': len(radii), 'frames': len(frame_times)}), flush=True)
        result = {'schema': 'schism.contact-bench-results/1', 'experiment_id': plan['id'],
                  'source_manifest_sha256': source['manifest_sha256'], 'units': scene['units'], 'cases': cases}
        write_json(out / 'results.json', result)
        outputs.append('results.json')
        check_sources()
        attempt.update(state='simulation_completed', ended_utc=now(), elapsed_s=time.perf_counter() - started,
                       outputs={name: {'sha256': digest(out / name), 'bytes': (out / name).stat().st_size} for name in outputs})
    except Exception as error:
        attempt.update(state='failed', error=type(error).__name__ + ': ' + str(error),
                       ended_utc=now(), elapsed_s=time.perf_counter() - started)
        raise
    finally:
        write_json(attempt_path, attempt)

if __name__ == '__main__':
    main()
