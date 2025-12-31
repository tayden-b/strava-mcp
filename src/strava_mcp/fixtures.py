
from datetime import datetime, timedelta

def get_mock_athlete():
    return {
        "id": 123456,
        "username": "mcp_runner",
        "firstname": "MCP",
        "lastname": "Runner",
        "bio": "I run on localhost.",
        "city": "San Francisco",
        "state": "CA",
        "country": "US",
        "sex": "M"
    }

def get_mock_activities(count=5):
    base_time = datetime.now()
    activities = []
    
    for i in range(count):
        start_time = base_time - timedelta(days=i*2)
        activities.append({
            "id": 1000 + i,
            "name": f"Mock Run {i+1}",
            "distance": 5000 + (i * 1000), # 5k + 1k increments
            "moving_time": 1800 + (i * 300),
            "elapsed_time": 1800 + (i * 300),
            "total_elevation_gain": 50 + (i * 10),
            "type": "Run",
            "sport_type": "Run",
            "start_date": start_time.isoformat(),
            "start_date_local": start_time.isoformat(), # Simplified
            "timezone": "(GMT-08:00) America/Los_Angeles"
        })
    return activities

def get_mock_activity_detail(activity_id):
    # Retrieve from a basic list or generate on fly
    return {
        "id": activity_id,
        "name": f"Detailed Mock Activity {activity_id}",
        "distance": 10000,
        "moving_time": 3600,
        "elapsed_time": 3600,
        "total_elevation_gain": 100,
        "type": "Run",
        "sport_type": "Run",
        "description": "This is a detailed mock description for dry-run mode.",
        "start_date": datetime.now().isoformat(),
        "calories": 800.0,
        "average_speed": 2.7,
        "max_speed": 4.5
    }
