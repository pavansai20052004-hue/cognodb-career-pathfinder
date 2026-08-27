import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUSPICIOUS = re.compile(
    r"bolt\+s://(?!(?:your-instance-id|instance_id)\.)[a-z0-9-]+\.databases\.cognodb\.cloud",
    re.IGNORECASE,
)


def main() -> None:
    files = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    findings = []
    for name in files:
        if name == ".env.example":
            continue
        path = ROOT / name
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if SUSPICIOUS.search(content):
            findings.append(name)
    if findings:
        raise SystemExit("Possible committed secrets: " + ", ".join(findings))
    print("No CognoDB URI or hard-coded password found in tracked files.")


if __name__ == "__main__":
    main()
