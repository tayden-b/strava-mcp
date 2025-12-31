
import json
import time
import logging
import httpx
from pathlib import Path
from typing import Dict, Any, Optional
from .config import Config

logger = logging.getLogger(__name__)

class AuthError(Exception):
    pass

class TokenManager:
    def __init__(self, token_file: Path = Config.CREDENTIALS_FILE):
        self.token_file = token_file
        self.tokens: Optional[Dict[str, Any]] = None
        self._load_tokens()

    def _load_tokens(self):
        """Load tokens from local file."""
        if not self.token_file.exists():
            logger.warning(f"No token file found at {self.token_file}")
            return
        
        try:
            with open(self.token_file, 'r') as f:
                self.tokens = json.load(f)
        except json.JSONDecodeError:
            logger.error("Failed to decode token file.")
            self.tokens = None

    def save_tokens(self, token_data: Dict[str, Any]):
        """Save tokens to local file."""
        Config.ensure_dirs()
        # Ensure we just keep the raw response from Strava
        self.tokens = token_data
        
        # Write efficiently
        with open(self.token_file, 'w') as f:
            json.dump(token_data, f, indent=2)
            
    def get_valid_access_token(self) -> str:
        """
        Returns a valid access token.
        Refreshes if expired.
        Raises AuthError if re-auth flow is needed.
        """
        if not self.tokens:
            raise AuthError("No credentials found. Please run 'uv run scripts/strava_auth.py' to login.")

        expires_at = self.tokens.get("expires_at", 0)
        # Refresh if expiring in next 5 minutes
        if time.time() > expires_at - 300:
            logger.info("Access token expired or expiring soon. Refreshing...")
            self._refresh_token()
            
        return self.tokens["access_token"]

    def _refresh_token(self):
        """Exchanges refresh_token for a new access_token."""
        refresh_token = self.tokens.get("refresh_token")
        if not refresh_token:
            raise AuthError("No refresh token available. Please re-authenticate.")

        client_id = Config.STRAVA_CLIENT_ID
        client_secret = Config.STRAVA_CLIENT_SECRET
        
        if not client_id or not client_secret:
             raise AuthError("Missing STRAVA_CLIENT_ID or STRAVA_CLIENT_SECRET in environment.")

        try:
            response = httpx.post(
                "https://www.strava.com/oauth/token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token
                },
                timeout=10.0
            )
            response.raise_for_status()
            new_tokens = response.json()
            
            # Update local state
            self.save_tokens(new_tokens)
            logger.info("Token refresh successful.")
            
        except httpx.HTTPError as e:
            logger.error(f"Failed to refresh token: {e}")
            raise AuthError(f"Token refresh failed: {e}. Please run auth script again.")
