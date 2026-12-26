
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OutreachRequest(BaseModel):
    member_id: str
    outcome: Literal[
        "reached",
        "no_answer",
        "wrong_number",
        "declined",
        "callback_requested"
    ]
    notes: str | None = Field(default=None, max_length=1000)
    contacted_at: datetime | None = None

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OutreachRequest(BaseModel):
    member_id: str
    outcome: Literal[
        "reached",
        "no_answer",
        "wrong_number",
        "declined",
        "callback_requested"
    ]
    notes: str | None = Field(default=None, max_length=1000)
    contacted_at: datetime | None = None
