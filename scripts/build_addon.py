"""Build the Blender add-on without downloading or installing anything."""
import argparse
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def build(destination, windows=False):
    files = {
        "pose_links/__init__.py": ROOT / "engines/blender/pose_links.py",
        "pose_links/speech_sync.py": ROOT / "scripts/speech_sync.py",
    }
    if windows:
        tools = ROOT / "tools"
        for name in ("rhubarb.exe", "LICENSE.md", "res/sphinx/cmudict-en-us.dict",
                     "res/sphinx/en-us.lm.bin", "res/sphinx/acoustic-model/mdef"):
            if not (tools / name).is_file():
                raise FileNotFoundError("Missing Windows speech resource: " + name)
        resources = [tools / "rhubarb.exe", tools / "LICENSE.md"]
        resources.extend(p for p in (tools / "res").rglob("*") if p.is_file())
        for path in resources:
            files["pose_links/tools/" + path.relative_to(tools).as_posix()] = path
    destination.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED, compresslevel=5) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Archive verification failed")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows", action="store_true", help="Bundle local Rhubarb for Windows")
    parser.add_argument("--out", type=Path, help="New ZIP path")
    args = parser.parse_args()
    default = "Pose-Links-Blender-Windows.zip" if args.windows else "Pose-Links-Blender.zip"
    print(build(args.out or ROOT / "dist" / default, args.windows))
