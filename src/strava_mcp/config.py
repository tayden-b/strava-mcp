
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

class Config:
    """Application configuration loaded from environment variables."""
    
    # Auth
    STRAVA_CLIENT_ID = os.getenv("STRAVA_CLIENT_ID", "")
    STRAVA_CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET", "")
    STRAVA_REDIRECT_URI = os.getenv("STRAVA_REDIRECT_URI", "http://localhost:8000/callback")
    
    # Paths
    # Default to ~/.config/strava-mcp
    APP_DIR = Path(os.getenv("APP_DIR", Path.home() / ".config" / "strava-mcp"))
    CREDENTIALS_FILE = APP_DIR / "credentials.json"
    CACHE_DB_FILE = APP_DIR / "cache.db"
    
    # Modes
    DRY_RUN = os.getenv("DRY_RUN", "0").lower() in ("1", "true", "yes")
    DEBUG = os.getenv("DEBUG", "0").lower() in ("1", "true", "yes")
    
    @classmethod
    def ensure_dirs(cls):
        """Ensure the configuration directory exists."""
        cls.APP_DIR.mkdir(parents=True, exist_ok=True)
