
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field

class SummaryActivity(BaseModel):
    """Minimal representation of a Strava activity for list views."""
    id: int
    name: str
    type: str = Field(alias="sport_type")
    start_date: datetime
    distance: float  # meters
    moving_time: int  # seconds
    elapsed_time: int # seconds
    total_elevation_gain: float # meters
    
    class Config:
        populate_by_name = True

class DetailedActivity(SummaryActivity):
    """More detailed activity representation if needed."""
    description: Optional[str] = None
    average_speed: Optional[float] = None
    max_speed: Optional[float] = None
    calories: Optional[float] = None

class AthleteProfile(BaseModel):
    id: int
    username: Optional[str] = None
    firstname: Optional[str] = None
    lastname: Optional[str] = None
    bio: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    sex: Optional[str] = None
