'use strict';
const path = require('node:path');
const { spawnSync } = require('node:child_process');

// JavaScript action context supplies runtime credentials. Keep them in the
// child environment, never workflow files or diagnostic output.
const args = [
  path.resolve(__dirname, '../../scripts/wait_pages_artifact.py'),
  '--artifact-name', process.env['INPUT_ARTIFACT-NAME'] || '',
  '--artifact-id', process.env['INPUT_ARTIFACT-ID'] || '',
  '--timeout', '120', '--interval', '3',
];
const result = spawnSync('python', args, {
  stdio: 'inherit',
  timeout: 150000, killSignal: 'SIGTERM',
  env: { ...process.env, GH_TOKEN: process.env.INPUT_TOKEN || '' },
});
if (result.error) process.stderr.write('::error::Artifact visibility helper failed or exceeded its 150-second process deadline\n');
process.exit(result.status === null ? 1 : result.status);
