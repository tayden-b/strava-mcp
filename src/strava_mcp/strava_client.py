
import httpx
import logging
from typing import Dict, Any, Optional
from urllib.parse import urlencode

from .config import Config
from .auth import TokenManager, AuthError
from .cache import CacheManager
from .rate_limit import RateLimiter, RateLimitExceeded
from . import fixtures

logger = logging.getLogger(__name__)

class StravaClient:
    BASE_URL = "https://www.strava.com/api/v3"

    def __init__(self):
        self.dry_run = Config.DRY_RUN
        
        if not self.dry_run:
            self.auth = TokenManager()
            self.rate_limiter = RateLimiter()
            self.cache = CacheManager()
        else:
            logger.info("StravaClient initialized in DRY RUN mode.")

    async def _request(self, method: str, endpoint: str, params: Optional[Dict] = None) -> Any:
        # Check cache for GET requests
        if method == "GET":
            cache_key = f"{endpoint}?{urlencode(params or {})}"
            cached = self.cache.get(cache_key)
            if cached:
                logger.info(f"Cache hit for {cache_key}")
                return cached

        # Check rate limits
        self.rate_limiter.check()

        # Get token
        token = self.auth.get_valid_access_token()
        headers = {"Authorization": f"Bearer {token}"}

        # Execute
        url = f"{self.BASE_URL}/{endpoint}"
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.request(method, url, headers=headers, params=params, timeout=10.0)
                
                # Update rate limits from headers
                self.rate_limiter.update_from_headers(
                    resp.headers.get("X-RateLimit-Usage"),
                    resp.headers.get("X-RateLimit-Limit")
                )
                
                if resp.status_code == 429:
                    raise RateLimitExceeded("Strava API returned 429 Too Many Requests.")
                
                resp.raise_for_status()
                data = resp.json()
                
                # Cache successful GETs
                if method == "GET":
                    # Simple TTL strategy: 5 mins for lists, 
                    # We could make this smarter based on endpoint
                    self.cache.set(cache_key, data, ttl_seconds=300)
                
                return data

            except httpx.HTTPError as e:
                logger.error(f"Strava API error: {e}")
                raise

    def get_athlete(self) -> Dict[str, Any]:
        if self.dry_run:
            return fixtures.get_mock_athlete()
        
        # synchronous wrapper for now, or we can make everything async
        # For FastMCP, async is better. Let's make the internal _request async but
        # we might need to be careful if FastMCP expects sync or async tools.
        # FastMCP supports async tools.
        # BUT, to keep it simple for this step, let's use httpx.run or make these async.
        # Decisions: Let's make public methods async.
        raise NotImplementedError("Use async_get_athlete")

    async def async_get_athlete(self) -> Dict[str, Any]:
        if self.dry_run:
            return fixtures.get_mock_athlete()
        return await self._request("GET", "athlete")

    async def async_list_activities(self, limit=30, page=1, before=None, after=None) -> list:
        if self.dry_run:
            return fixtures.get_mock_activities(count=limit)
        
        params = {"per_page": limit, "page": page}
        if before: params["before"] = before
        if after: params["after"] = after
        
        return await self._request("GET", "athlete/activities", params=params)

    async def async_get_activity(self, activity_id: int) -> Dict[str, Any]:
        if self.dry_run:
            return fixtures.get_mock_activity_detail(activity_id)
        
        # Cache detailed activity longer?
        # For now, relying on standard _request cache logic (5 mins)
        # In a real app we might want immutable activities cached longer.
        return await self._request("GET", f"activities/{activity_id}")
