"""Build the self-contained classroom copy from committed page sources."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("index.html", "style.css", "app.js", "browser-compat.js",
         "investigation-model.js", "lab-core.js", "README.md", "ENGINE.md")

def main():
    paths = [ROOT / name for name in NAMES]
    paths += sorted(p for p in (ROOT / "assets").rglob("*") if p.is_file())
    paths += [ROOT / "data" / "provenance.json"]
    paths += [ROOT / "scripts" / "check-core.js", Path(__file__).resolve()]
    manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in paths}
    dest = ROOT / "Ground_Robotics_Classroom_Copy.zip"
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in paths:
            info = zipfile.ZipInfo("Ground_Robotics_Lab/" + path.relative_to(ROOT).as_posix(),
                                   date_time=(2026, 12, 3, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
        info = zipfile.ZipInfo("Ground_Robotics_Lab/SOURCE_HASHES.json", date_time=(2026,12,3,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"file": dest.name, "bytes": dest.stat().st_size,
                      "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                      "source_files": len(paths)}, indent=2))

if __name__ == "__main__":
    main()
