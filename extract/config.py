"""Read the project's .env without replacing existing shell/Docker settings."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_environment():
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    key_path = os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH")
    if key_path and not Path(key_path).is_absolute():
        os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"] = str((PROJECT_ROOT / key_path).resolve())


def snowflake_settings():
    load_environment()
    required = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PRIVATE_KEY_PATH"]
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise ValueError("Please fill in the project .env: " + ", ".join(missing))
    private_key = os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"]
    if not Path(private_key).is_file():
        raise ValueError("SNOWFLAKE_PRIVATE_KEY_PATH does not point to an existing file")
    return {
        "account": os.environ["SNOWFLAKE_ACCOUNT"].strip(),
        "user": os.environ["SNOWFLAKE_USER"].strip(),
        "role": os.getenv("SNOWFLAKE_ROLE") or "SYSADMIN",
        "private_key_file": private_key,
    }
