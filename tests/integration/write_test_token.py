import os
from datetime import datetime, timedelta, timezone

import jwt


secret = os.environ["AUTH_SECRET_KEY"]
now = datetime.now(timezone.utc)
token = jwt.encode(
    {
        "sub": "legacy-mcp-integration",
        "director": "owner",
        "human": False,
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "iss": "legacy-hub",
        "aud": "legacy-hub-api",
    },
    secret,
    algorithm="HS256",
)
print(f"LEGACY_HUB_TOKEN={token}")
