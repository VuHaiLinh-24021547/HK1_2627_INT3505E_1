import argparse
import os
import time
import jwt


def main():
    parser = argparse.ArgumentParser(description="Generate JWT for testing app_secure.py")
    parser.add_argument("--sub", default="alice", help="Subject (user id)")
    parser.add_argument(
        "--ttl",
        type=int,
        default=3600,
        help="Time-to-live in seconds (use negative value to generate an expired token)",
    )
    args = parser.parse_args()

    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise SystemExit("Error: JWT_SECRET environment variable is required")

    payload = {
        "sub": args.sub,
        "exp": int(time.time()) + args.ttl,
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    print(token)


if __name__ == "__main__":
    main()
