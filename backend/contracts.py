from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=3, max_length=1200)
    category: Literal["HR", "IT"]
    priority: Literal["Low", "Normal", "High"]


TOOLS = {
    "get_my_leave_balance",
    "get_my_leave_history",
    "list_my_tickets",
    "get_ticket_details",
    "create_ticket",
}
