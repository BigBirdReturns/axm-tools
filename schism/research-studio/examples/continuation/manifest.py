#!/usr/bin/env python3
"""Record or verify the complete source closure; input overrides remain separate run inputs."""
import argparse
from common import ROOT, check_source, identity, source_files, write_json

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Issue a new manifest after intentional source changes")
    args = parser.parse_args()
    if args.write:
        write_json(ROOT / "SOURCE-MANIFEST.json", {"schema": "schism.inert-continuation-source/1",
                   "files": [{"path": name, **identity(ROOT / name)} for name in source_files()]})
    print(check_source())

if __name__ == "__main__":
    main()
