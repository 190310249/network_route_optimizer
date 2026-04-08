#!/usr/bin/env python3
"""
scripts/generate_secrets.py

Generates all required .env secrets without needing Django installed.
Uses only Python stdlib.

Usage:
    python3 scripts/generate_secrets.py
    python3 scripts/generate_secrets.py --write   # writes directly to .env
"""

import argparse
import secrets
import string


def generate_key(length: int = 50) -> str:
    """Equivalent to Django's get_random_secret_key()."""
    chars = string.ascii_letters + string.digits + "!@#$%^&*(-_=+)"
    return "".join(secrets.choice(chars) for _ in range(length))


def generate_password(length: int = 32) -> str:
    """Strong alphanumeric password (safe for env files and connection strings)."""
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


def main():
    parser = argparse.ArgumentParser(description="Generate secrets for .env")
    parser.add_argument(
        "--write", action="store_true",
        help="Write generated values directly into .env (creates it from .env.example if missing)"
    )
    args = parser.parse_args()

    values = {
        "SECRET_KEY": generate_key(50),
        "JWT_SECRET_KEY": generate_key(50),
        "POSTGRES_PASSWORD": generate_password(32),
        "REDIS_PASSWORD": generate_password(32),
    }

    print("\n🔑  Generated secrets:\n")
    for k, v in values.items():
        print(f"  {k}={v}")

    if args.write:
        import os
        from pathlib import Path

        env_path = Path(".env")
        example_path = Path(".env.example")

        if not env_path.exists():
            if example_path.exists():
                import shutil
                shutil.copy(example_path, env_path)
                print(f"\n✅  Created .env from .env.example")
            else:
                print("\n❌  .env.example not found — cannot create .env")
                return

        content = env_path.read_text()
        for key, value in values.items():
            import re
            # Replace placeholder line for this key
            content = re.sub(
                rf"^{key}=.*$",
                f"{key}={value}",
                content,
                flags=re.MULTILINE,
            )

        env_path.write_text(content)
        print(f"\n✅  Secrets written to .env")
        print("⚠️   Review and fill in remaining values (ALLOWED_HOSTS, CORS, etc.)")
    else:
        print("\n💡  Tip: run with --write to populate .env automatically")
        print("    python3 scripts/generate_secrets.py --write\n")


if __name__ == "__main__":
    main()
