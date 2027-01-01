"""Run dbt with the root .env: python -m extract.run_dbt debug/build/parse."""

import subprocess
import sys
from pathlib import Path

from extract.config import PROJECT_ROOT, load_environment


def main(args=None):
    args = sys.argv[1:] if args is None else args
    if not args:
        print("Usage: python -m extract.run_dbt <debug|build|parse|test|...>")
        return 2
    load_environment()
    executable = Path(sys.executable).with_name("dbt")
    if not executable.is_file():
        print("dbt is not installed in this environment. Run: pip install -e '.[dbt]'")
        return 2
    project = str(PROJECT_ROOT / "dbt")
    return subprocess.run(
        [str(executable), *args, "--project-dir", project, "--profiles-dir", project],
        cwd=PROJECT_ROOT,
        check=False,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
