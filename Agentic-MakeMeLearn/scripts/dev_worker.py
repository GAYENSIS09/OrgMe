"""Load local configuration and launch the Celery worker for development."""

from __future__ import annotations

import subprocess
import sys

from dev_api import ROOT, build_environment, load_dotenv


def main() -> int:
    load_dotenv(ROOT / ".env")
    env = build_environment(None)
    command = [
        sys.executable,
        "-m",
        "celery",
        "-A",
        "app.workers.celery_app.celery_app",
        "worker",
        "--loglevel=info",
        "--pool=solo",
    ]
    subprocess.run(command, cwd=ROOT, env=env, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
