
import os
import sys
import os
# Add src to path so we can import strava_mcp without installing
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import webbrowser
import httpx
from urllib.parse import urlencode, urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from strava_mcp.config import Config
from strava_mcp.auth import TokenManager

# Configuration
PORT = 8000
REDIRECT_URI = f"http://localhost:{PORT}/callback"
SCOPES = "activity:read_all,read"

class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/callback":
            params = parse_qs(parsed.query)
            code = params.get('code', [None])[0]
            error = params.get('error', [None])[0]
            
            if error:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(f"Error: {error}".encode())
                print(f"Auth failed: {error}")
                return

            if code:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Authorization successful! You can close this window.")
                self.server.auth_code = code
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"No code found.")
        else:
            self.send_response(404)
            self.end_headers()

def main():
    client_id = Config.STRAVA_CLIENT_ID or os.getenv("STRAVA_CLIENT_ID")
    client_secret = Config.STRAVA_CLIENT_SECRET or os.getenv("STRAVA_CLIENT_SECRET")

    if not client_id or not client_secret:
        print("Error: STRAVA_CLIENT_ID and STRAVA_CLIENT_SECRET must be set.")
        sys.exit(1)

    # 1. Start Server
    server = HTTPServer(('localhost', PORT), CallbackHandler)
    server.auth_code = None
    
    # 2. Get Auth URL
    params = {
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPES
    }
    auth_url = f"https://www.strava.com/oauth/authorize?{urlencode(params)}"
    
    print(f"Opening browser to: {auth_url}")
    webbrowser.open(auth_url)
    
    print(f"Waiting for callback on port {PORT}...")
    while server.auth_code is None:
        server.handle_request()
        
    code = server.auth_code
    print(f"Received code: {code}")
    
    # 3. Exchange for Token
    print("Exchanging code for tokens...")
    try:
        resp = httpx.post(
            "https://www.strava.com/oauth/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "grant_type": "authorization_code"
            }
        )
        if resp.status_code != 200:
            print(f"Error response: {resp.text}")
        resp.raise_for_status()
        tokens = resp.json()
        
        # 4. Save
        tm = TokenManager()
        tm.save_tokens(tokens)
        print(f"Tokens saved to {tm.token_file}")
        
    except Exception as e:
        print(f"Failed to exchange token: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
