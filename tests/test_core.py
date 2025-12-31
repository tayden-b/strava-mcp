
import pytest
import time
import os
import tempfile
from strava_mcp.cache import CacheManager
from strava_mcp.rate_limit import RateLimiter, RateLimitExceeded

# Cache Tests
def test_cache_set_get():
    # Use a temp file
    with tempfile.NamedTemporaryFile() as tmp:
        cm = CacheManager(db_path=tmp.name)
        cm.set("foo", {"bar": "baz"}, ttl_seconds=10)
        
        val = cm.get("foo")
        assert val == {"bar": "baz"}

def test_cache_expiry():
    with tempfile.NamedTemporaryFile() as tmp:
        cm = CacheManager(db_path=tmp.name)
        cm.set("quick", "gone", ttl_seconds=0.1)
        time.sleep(0.2)
        assert cm.get("quick") is None

# Rate Limit Tests
def test_rate_limit_parsing():
    rl = RateLimiter()
    # Usage: 50/15min, 500/day
    # Limit: 100/15min, 1000/day
    rl.update_from_headers("50,500", "100,1000")
    
    assert rl.usage_15m == 50
    assert rl.usage_daily == 500
    assert rl.limit_15m == 100

def test_rate_limit_check():
    rl = RateLimiter()
    rl.update_from_headers("96,500", "100,1000")
    
    # 96 > 95 (buffer) -> Should raise
    with pytest.raises(RateLimitExceeded):
        rl.check()
