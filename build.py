"""Build a native single-file executable on the current operating system."""

from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent
    build_dir = root / ".build"
    build_dir.mkdir(exist_ok=True)
    windows = sys.platform == "win32"
    platform = "windows" if windows else "linux"
    options = ["--windowed"] if windows else []
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", *options,
        "--name", "kicad-eskd-frame-generator", "--specpath", str(build_dir),
        "--workpath", str(build_dir / platform), "--distpath", str(root / "dist" / platform),
        str(root / "app.py"),
    ], cwd=root, check=True)


if __name__ == "__main__":
    main()
