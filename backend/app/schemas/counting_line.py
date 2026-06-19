"""
Counting line schemas.

These schemas define request and response data for counting line operations.
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CountingLineCreate(BaseModel):
    """
    Schema used when creating or updating a counting line.
    """

    x1: int = Field(..., ge=0)
    y1: int = Field(..., ge=0)
    x2: int = Field(..., ge=0)
    y2: int = Field(..., ge=0)

    frame_width: int = Field(..., gt=0)
    frame_height: int = Field(..., gt=0)

    direction: Literal[
        "left_to_right",
        "right_to_left",
        "top_to_bottom",
        "bottom_to_top",
    ]

    @model_validator(mode="after")
    def validate_line_points(self) -> "CountingLineCreate":
        """
        Validate that the line points are inside the frame
        and that the line has real length.
        """

        if self.x1 == self.x2 and self.y1 == self.y2:
            raise ValueError("Counting line start and end points cannot be the same.")

        if self.x1 >= self.frame_width or self.x2 >= self.frame_width:
            raise ValueError("Counting line x coordinates must be inside frame width.")

        if self.y1 >= self.frame_height or self.y2 >= self.frame_height:
            raise ValueError("Counting line y coordinates must be inside frame height.")

        return self


class CountingLineRead(CountingLineCreate):
    """
    Schema returned after creating or reading a counting line.
    """

    id: uuid.UUID
    session_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)