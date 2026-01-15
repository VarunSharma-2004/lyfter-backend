from pydantic import BaseModel, Field, field_validator
from typing import Optional
import re
from datetime import datetime

class MessageIn(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_msisdn: str = Field(..., alias="from")
    to_msisdn: str = Field(..., alias="to")
    ts: str
    text: Optional[str] = Field(None, max_length=4096)

    @field_validator("from_msisdn", "to_msisdn")
    @classmethod
    def validate_e164(cls, v):
        if not re.fullmatch(r"\+[1-9]\d{6,14}", v):
            raise ValueError("invalid E.164 format")
        return v

    @field_validator("ts")
    @classmethod
    def validate_ts(cls, v):
        datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ")
        return v
