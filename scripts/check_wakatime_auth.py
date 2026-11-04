"""Fail before expensive GitHub collection when WakaTime rejects credentials."""

import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def check_access(token, opener=urlopen):
    if not token:
        raise RuntimeError("WAKATIME_API_KEY secret is missing; store a personal OAuth token from https://wakatime.com/oauth in it.")
    request = Request(
        "https://wakatime.com/api/v1/users/current/stats/last_7_days",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with opener(request, timeout=30) as response:
            # 202 means authentication succeeded and stats are being calculated.
            if response.status not in (200, 202):
                raise RuntimeError(f"WakaTime returned unexpected HTTP {response.status}.")
    except HTTPError as error:
        if error.code in (401, 403):
            raise RuntimeError(
                f"WakaTime authentication failed (HTTP {error.code}). "
                "API keys are write-only; replace the WAKATIME_API_KEY repository secret "
                "with a personal OAuth token from https://wakatime.com/oauth "
                "with read_stats access, then rerun this workflow."
            ) from None
        raise RuntimeError(f"WakaTime preflight failed (HTTP {error.code}); retry after the service recovers.") from None
    except (URLError, TimeoutError):
        # Never print request headers or remote error bodies containing credentials.
        raise RuntimeError("WakaTime preflight failed: network error or timeout.") from None


if __name__ == "__main__":
    try:
        check_access(os.environ.get("WAKATIME_API_KEY", "").strip())
    except RuntimeError as error:
        print(f"::error::{error}", file=sys.stderr)
        sys.exit(1)
    print("WakaTime read access verified.")
