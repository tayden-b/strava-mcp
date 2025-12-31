
import logging
import time
from typing import Tuple, Optional

logger = logging.getLogger(__name__)

class RateLimitExceeded(Exception):
    """Raised when local estimation indicates we are hitting limits."""
    pass

class RateLimiter:
    def __init__(self):
        # 15-minute limit
        self.limit_15m = 100
        self.usage_15m = 0
        
        # Daily limit
        self.limit_daily = 1000
        self.usage_daily = 0
        
        self.last_update = 0

    def update_from_headers(self, usage_str: Optional[str], limit_str: Optional[str]):
        """
        Parse Strava headers.
        Example Usage: "1,19" (1 call 15-min, 19 calls daily)
        Example Limit: "100,1000"
        """
        if not usage_str or not limit_str:
            return

        try:
            u_15, u_day = map(int, usage_str.split(','))
            l_15, l_day = map(int, limit_str.split(','))
            
            self.usage_15m = u_15
            self.usage_daily = u_day
            self.limit_15m = l_15
            self.limit_daily = l_day
            self.last_update = time.time()
        except ValueError:
            logger.warning(f"Failed to parse rate limit headers: {usage_str} / {limit_str}")

    def check(self):
        """
        Check if we are exceeding limits.
        We add a safety buffer (e.g. stop at 95% usage) to be safe.
        """
        buffer_15m = self.limit_15m * 0.95
        buffer_daily = self.limit_daily * 0.95
        
        if self.usage_15m >= buffer_15m:
            raise RateLimitExceeded(f"Approaching 15-min rate limit: {self.usage_15m}/{self.limit_15m}")
            
        if self.usage_daily >= buffer_daily:
            raise RateLimitExceeded(f"Approaching daily rate limit: {self.usage_daily}/{self.limit_daily}") 

    def get_status(self) -> dict:
        return {
            "15_min": {"usage": self.usage_15m, "limit": self.limit_15m},
            "daily": {"usage": self.usage_daily, "limit": self.limit_daily}
        }
