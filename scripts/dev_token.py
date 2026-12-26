import argparse
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mint a short-lived local development JWT."
    )
    parser.add_argument("--subject", required=True)
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--department", required=True)
    parser.add_argument(
        "--clearance",
        choices=["Public", "Internal", "Confidential", "Restricted"],
        default="Internal",
    )
    parser.add_argument("--role", action="append", default=[])
    parser.add_argument("--minutes", type=int, default=30)
    args = parser.parse_args()

    if not 1 <= args.minutes <= 120:
        parser.error("--minutes must be between 1 and 120")

    settings = get_settings()
    secret = settings.jwt_secret.get_secret_value()
    if len(secret) < 32:
        parser.error("Set JWT_SECRET to at least 32 characters first")

    now = datetime.now(UTC)
    claims = {
        "sub": args.subject,
        "tenant_id": args.tenant,
        "department": args.department,
        "clearance": args.clearance,
        "roles": args.role,
        "iat": now,
        "exp": now + timedelta(minutes=args.minutes),
    }
    if settings.jwt_issuer:
        claims["iss"] = settings.jwt_issuer
    if settings.jwt_audience:
        claims["aud"] = settings.jwt_audience

    print(jwt.encode(claims, secret, algorithm="HS256"))


if __name__ == "__main__":
    main()
