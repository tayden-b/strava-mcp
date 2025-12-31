
import sys
import os
# Add src to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from strava_mcp.cache import CacheManager
from strava_mcp.config import Config

def main():
    print(f"Clearing cache at {Config.CACHE_DB_FILE}...")
    cache = CacheManager()
    cache.clear()
    print("Cache cleared.")

if __name__ == "__main__":
    main()
