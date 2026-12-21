import hashlib
import hmac
import json
from urllib.parse import quote

import requests


def callback_token(secret, call_id):
    return hmac.new(secret.encode(), str(call_id).encode(), hashlib.sha256).hexdigest()


def place_call(config, call, briefing):
    url = (
        "https://apps.sarvam.ai/api/outbounds/v1/orgs/"
        f"{quote(config.org_id, safe='')}/workspaces/{quote(config.workspace_id, safe='')}/outbounds"
    )
    response = requests.post(
        url,
        headers={"X-API-Key": config.api_key.get_secret_value()},
        json={
            "app_config": {
                "app_id": call["app_id"],
                "app_version": call["app_version"],
                "connection_config": {
                    "connection_id": config.connection_id,
                    "agent_phone_number": config.agent_phone,
                },
                "agent_variables": {
                    "standup_slot": call["slot"],
                    "business_date": str(call["call_date"]),
                    "briefing": json.dumps(briefing, ensure_ascii=False, default=str),
                },
            },
            "user_config": {"user_phone_number": config.owner_phone},
            "webhook_config": {
                "url": str(config.callback_url),
                "metadata": {
                    "call_id": str(call["id"]),
                    "callback_token": callback_token(config.callback_secret.get_secret_value(), call["id"]),
                },
            },
        },
        timeout=(5, 20),
        allow_redirects=False,
    )
    if not response.ok or 300 <= response.status_code < 400:
        response.raise_for_status()
        raise ValueError("Unexpected Sarvam response")
    attempt_id = response.json().get("attempt_id")
    if not isinstance(attempt_id, str) or not attempt_id or len(attempt_id) > 200:
        raise ValueError("Sarvam response has no valid attempt ID")
    return attempt_id
