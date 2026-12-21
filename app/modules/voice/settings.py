import os
from datetime import time
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, SecretStr


Phone = Annotated[str, Field(pattern=r"^\+[1-9][0-9]{7,14}$")]


class VoiceSettings(BaseModel):
    business_id: UUID
    owner_phone: Phone
    agent_phone: Phone
    org_id: Annotated[str, Field(min_length=1)]
    workspace_id: Annotated[str, Field(min_length=1)]
    app_id: Annotated[str, Field(min_length=1)]
    app_version: Annotated[int, Field(ge=1)]
    connection_id: Annotated[str, Field(min_length=1)]
    api_key: SecretStr
    callback_url: HttpUrl
    callback_secret: SecretStr
    morning_time: time = time(9)
    evening_time: time = time(21)

    @classmethod
    def from_environment(cls):
        values = {
            "business_id": "VOICE_BUSINESS_ID",
            "owner_phone": "VOICE_OWNER_PHONE",
            "agent_phone": "VOICE_AGENT_PHONE",
            "org_id": "SARVAM_ORG_ID",
            "workspace_id": "SARVAM_WORKSPACE_ID",
            "app_id": "SARVAM_APP_ID",
            "app_version": "SARVAM_APP_VERSION",
            "connection_id": "SARVAM_CONNECTION_ID",
            "api_key": "SARVAM_VOICE_API_KEY",
            "callback_url": "VOICE_CALLBACK_URL",
            "callback_secret": "VOICE_CALLBACK_SECRET",
            "morning_time": "VOICE_MORNING_TIME",
            "evening_time": "VOICE_EVENING_TIME",
        }
        config = cls.model_validate({
            field: os.environ[name] for field, name in values.items() if name in os.environ
        })
        if (config.callback_url.scheme != "https" or config.callback_url.username
                or config.callback_url.password or config.callback_url.query
                or config.callback_url.fragment):
            raise ValueError("VOICE_CALLBACK_URL must be an HTTPS endpoint")
        if len(config.callback_secret.get_secret_value()) < 32 or not config.api_key.get_secret_value():
            raise ValueError("Voice callback secret or API key is missing")
        if not config.morning_time < time(12) <= config.evening_time:
            raise ValueError("Configure distinct morning and evening call times")
        return config
