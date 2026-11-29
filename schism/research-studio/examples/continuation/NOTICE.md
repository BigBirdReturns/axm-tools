# Source notice

This example and its adapters are part of Research Studio, licensed under Apache-2.0; the full license is included as LICENSE.

engine/physics_v33.py is an unchanged 23,412-byte copy of the Cantos world-afterlife v3.3 fine-structure ball test model builder previously included by Research Studio's public-contact example. Its SHA-256 is 3116bd212ea0468842b315c82ec22439c79b4d784e4fd1cc44c86740196ecde7. The adapter calls the existing plane_xml, box_xml, ball_xml and build_model functions. The original room-study inputs and private exports are not included or required.

The authored scene, continuation plan, complete-state handoff, receiving adapter, source manifest, lifecycle adapter and numerical comparison belong to this new example. They preserve the original builder's physics parameters.

Runtime dependencies are installed from their original upstream distributions:
- MuJoCo core 4.0.1: Apache-2.0, https://github.com/google-deepmind/mujoco
- NumPy 2.3.5: BSD-3-Clause, https://numpy.org/doc/stable/license.html
- SciPy 1.18.1: BSD-3-Clause, https://scipy.org/about/

No dependency binaries are redistributed here. Their distributions retain their bundled notices. The source closure has no private host, workspace, account, room export, controller or training dependency.
