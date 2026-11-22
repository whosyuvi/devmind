import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

# Repos are downloaded here: backend/data/repos/ (this folder is in .gitignore)
REPOS_DIR = Path(__file__).resolve().parent.parent / "data" / "repos"

# We never walk into these folders
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__",
             "dist", "build", ".next", "target", ".idea", ".vscode"}

# Large auto-generated files that are useless for code search
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock"}

# Only files with these extensions are considered useful
ALLOWED_EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".c", ".cpp",
                      ".h", ".go", ".rs", ".md", ".json", ".yml", ".yaml",
                      ".toml", ".sql", ".html", ".css", ".txt"}

MAX_FILE_SIZE = 200 * 1024  # skip files bigger than 200 KB

# Only URLs like https://github.com/owner/repo are allowed
GITHUB_URL = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)


def parse_github_url(url: str) -> tuple[str, str]:
    match = GITHUB_URL.match(url)
    if not match:
        raise ValueError("Only URLs like https://github.com/owner/repo are allowed")
    return match.group(1), match.group(2)


def clone_repo(url: str) -> Path:
    owner, repo = parse_github_url(url)
    dest = REPOS_DIR / f"{owner}__{repo}"
    if dest.exists():
        print(f"Already downloaded: {dest}")
        return dest
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    print("Downloading...")
    # --depth 1 downloads only the latest code, not the full history (faster)
    subprocess.run(["git", "clone", "--depth", "1", url, str(dest)], check=True)
    return dest


def list_eligible_files(repo_path: Path) -> list[dict]:
    files = []
    for folder, dirs, names in os.walk(repo_path):
        # Editing dirs in place stops os.walk from entering junk folders
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in names:
            if name in SKIP_FILES or name.startswith("."):
                continue
            if name.upper().startswith(("LICENSE", "COPYING")):
                continue
            path = Path(folder) / name
            # Skip symlinks: they can point to files outside the repo
            if path.is_symlink():
                continue
            if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                continue
            size = path.stat().st_size
            if size == 0 or size > MAX_FILE_SIZE:
                continue
            files.append({"path": path.relative_to(repo_path).as_posix(), "size": size})
    return files


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m app.ingest <github-repo-url>")
        return
    repo_path = clone_repo(sys.argv[1])
    files = list_eligible_files(repo_path)

    total_kb = sum(f["size"] for f in files) / 1024
    print(f"\nUseful files: {len(files)}  (total {total_kb:.0f} KB)")

    print("\nBy extension:")
    by_ext = Counter(Path(f["path"]).suffix for f in files)
    for ext, count in by_ext.most_common():
        print(f"  {ext:8} {count}")

    print("\nFirst 5 files:")
    for f in files[:5]:
        print(" ", f["path"])


if __name__ == "__main__":
    main()