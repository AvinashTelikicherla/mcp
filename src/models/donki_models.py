from enum import Enum
from typing import Optional, Sequence

from pydantic import BaseModel, Field


# ============= Enums for tools =============
class DonkiTools(str, Enum):
    CME = "cme"
    FLR = "solar_flare"
    GST = "geomagnetic_storm"


# ============= Pydantic models =============
class DateRangeInput(BaseModel):
    startDate: Optional[str] = Field(
        None,
        description="Start date in format YYYY-MM-DD; defaults to 30 days before today (UTC)",
    )
    endDate: Optional[str] = Field(
        None,
        description="End date in format YYYY-MM-DD; defaults to today (UTC)",
    )


class CMEInput(DateRangeInput):
    """Input model for CME API"""

    pass


class FLRInput(DateRangeInput):
    """Input model for Solar Flare API"""

    pass


class GSTInput(DateRangeInput):
    """Input model for Geomagnetic Storm API"""

    pass


class APIResult(BaseModel):
    """Generic wrapper for DONKI API response"""

    data: list
