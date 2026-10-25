"""Dependency-free Git file, Markdown link and secret-pattern safeguards."""

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    files = set(
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .rstrip("\0")
        .split("\0")
    )
    patterns = [
        r"gh[pousr]_[A-Za-z0-9]{20,}",
        r"github_pat_[A-Za-z0-9_]{20,}",
        r"AIza[0-9A-Za-z_-]{30,}",
        "-----BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        r'"private_key"\s*:',
        r"https://[^\s/@]+:[^\s/@]+@",
    ]
    errors = []
    links = 0
    for name in sorted(files):
        path = ROOT / name
        if not path.is_file():
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            errors.append(f"Forbidden environment file: {name}")
        text = path.read_bytes().decode("utf-8", errors="ignore")
        if any(re.search(pattern, text) for pattern in patterns):
            errors.append(
                f"Potential secret in {name}; inspect locally without printing its value"
            )
        if path.suffix == ".md":
            if sum(line.startswith("```") for line in text.splitlines()) % 2:
                errors.append(f"Unbalanced Markdown fences: {name}")
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                parsed = urlsplit(target.strip("<>"))
                if parsed.scheme:
                    continue
                if parsed.path:
                    links += 1
                    if not (path.parent / unquote(parsed.path)).is_file():
                        errors.append(f"Missing link in {name}: {parsed.path}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(
        f"PASS: {len(files)} selected files; {links} local Markdown links; secret-pattern checks"
    )


if __name__ == "__main__":
    main()
