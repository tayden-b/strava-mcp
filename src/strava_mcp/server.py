
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Any
from mcp.server.fastmcp import FastMCP
from mcp.types import Resource

from .strava_client import StravaClient
from .models import SummaryActivity, AthleteProfile
from .config import Config

# Initialize FastMCP
mcp = FastMCP("strava-mcp")

# Initialize Client
client = StravaClient()

@mcp.tool()
async def get_athlete_profile() -> str:
    """
    Get the authenticated athlete's profile.
    Returns JSON string of the profile.
    """
    data = await client.async_get_athlete()
    # Filter using Pydantic model to keep it clean, or return raw if small
    # Using model for cleaner output
    profile = AthleteProfile(**data)
    return profile.model_dump_json()

@mcp.tool()
async def list_activities(
    before: Optional[str] = None,
    after: Optional[str] = None,
    per_page: int = 30,
    page: int = 1
) -> str:
    """
    List recent activities.
    Args:
        before: ISO formatted date or epoch to get activities before
        after: ISO formatted date or epoch to get activities after
        per_page: Number of items per page (default 30)
        page: Page number (default 1)
    """
    activities_data = await client.async_list_activities(
        limit=per_page, 
        page=page, 
        before=before, 
        after=after
    )
    
    # Minimize output
    summaries = [SummaryActivity(**a).model_dump() for a in activities_data]
    
    return json.dumps({
        "activities": summaries,
        "count": len(summaries),
        "page": page
    }, default=str)

@mcp.tool()
async def get_activity(activity_id: int) -> str:
    """
    Get detailed information about a specific activity.
    """
    data = await client.async_get_activity(activity_id)
    return json.dumps(data, default=str)

@mcp.tool()
async def weekly_summary(week_start_date: str) -> str:
    """
    Generate a summary of activities for a specific week.
    Args:
        week_start_date: Start date of the week (YYYY-MM-DD), preferably Monday.
    """
    try:
        start_dt = datetime.fromisoformat(week_start_date)
    except ValueError:
        return "Error: Invalid date format. Use YYYY-MM-DD."
        
    end_dt = start_dt + timedelta(days=7)
    
    # Fetch activities for this range
    # calls to strava API use epoch timestamps for before/after
    after_epoch = int(start_dt.timestamp())
    before_epoch = int(end_dt.timestamp())
    
    # We might need pagination if user is very active, but one page (100) usually enough for a week
    activities = await client.async_list_activities(
        after=after_epoch, 
        before=before_epoch, 
        limit=100
    )
    
    # Aggregation
    total_dist = 0.0
    total_time = 0
    total_elev = 0.0
    by_sport = {}
    
    for act in activities:
        sport = act.get("sport_type", "Unknown")
        dist = act.get("distance", 0)
        moving_time = act.get("moving_time", 0)
        elev = act.get("total_elevation_gain", 0)
        
        total_dist += dist
        total_time += moving_time
        total_elev += elev
        
        if sport not in by_sport:
            by_sport[sport] = {"count": 0, "distance": 0, "time": 0}
        
        by_sport[sport]["count"] += 1
        by_sport[sport]["distance"] += dist
        by_sport[sport]["time"] += moving_time

    return json.dumps({
        "period": {
            "start": week_start_date,
            "end": end_dt.date().isoformat()
        },
        "totals": {
            "distance_km": round(total_dist / 1000, 2),
            "moving_time_hours": round(total_time / 3600, 2),
            "elevation_gain_m": round(total_elev, 2),
            "activity_count": len(activities)
        },
        "by_sport": by_sport
    }, indent=2)

@mcp.resource("strava://athlete/profile")
async def resource_profile() -> str:
    """Current athlete profile"""
    data = await client.async_get_athlete()
    return json.dumps(data, default=str)

@mcp.resource("strava://activities/recent")
async def resource_recent() -> str:
    """Most recent 10 activities"""
    data = await client.async_list_activities(limit=10)
    summaries = [SummaryActivity(**a).model_dump() for a in data]
    return json.dumps(summaries, default=str)

@mcp.prompt()
def weekly_training_review() -> str:
    return """
    Review my training for the past week.
    1. Call weekly_summary(week_start="YYYY-MM-DD") for the last Monday.
    2. Analyze the volume (distance/time) and intensity (elevation/pace if available).
    3. Provide 3 key takeaways:
       - What went well?
       - What was the main focus (e.g. endurance vs climbing)?
       - Suggest one adjustment for next week.
    """

@mcp.prompt()
def next_week_plan() -> str:
    return """
    Draft a training plan for next week based on my recent history.
    1. Check strava://activities/recent to see what I've been doing.
    2. Propose a balanced mix of Easy, Long, and Workout days.
    3. Output a simple table: Day | Activity Type | Duration/Distance | Intensity.
    """

if __name__ == "__main__":
    mcp.run()
