"""Phase 7: Run Google Fonts QA (Fontspector or FontBakery) on rebuilt fonts/*.ttf."""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FONTS = sorted((REPO / "fonts").glob("*.ttf"))
REPORTS = REPO / "reports"
REPORTS.mkdir(exist_ok=True)


def main():
    if not FONTS:
        print("No compiled fonts found in fonts/. Run build.sh or build.ps1 first.")
        sys.exit(1)

    fontspector = shutil.which("fontspector")
    if fontspector:
        out = REPORTS / "fontspector_rebuilt.md"
        cmd = [
            fontspector,
            "--profile", "googlefonts",
            "--skip-network",
            "-l", "warn",
            "--succinct",
            "--ghmarkdown", str(out),
            *(str(f) for f in FONTS),
        ]
        print("Running:", " ".join(cmd))
        res = subprocess.run(cmd, check=False)
        print(f"Report written to {out} (exit={res.returncode})")
        sys.exit(0)

    fontbakery = shutil.which("fontbakery")
    if fontbakery:
        out = REPORTS / "fontbakery_rebuilt.md"
        cmd = [fontbakery, "check-googlefonts", "--ghmarkdown", str(out), *(str(f) for f in FONTS)]
        print("Running:", " ".join(cmd))
        res = subprocess.run(cmd, check=False)
        print(f"Report written to {out} (exit={res.returncode})")
        sys.exit(0)

    print("Neither fontspector nor fontbakery found on PATH.")
    sys.exit(1)


if __name__ == "__main__":
    main()
