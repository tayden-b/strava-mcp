
import os
import sys
import json
import subprocess
import time

def run_smoke_test():
    print("Starting Strava MCP Server smoke test...")
    
    env = os.environ.copy()
    if "DRY_RUN" not in env:
        print("Enabling DRY_RUN=1 for test")
        env["DRY_RUN"] = "1"
    
    # Ensure src is in PYTHONPATH
    # Determine project root relative to this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    src_path = os.path.join(project_root, "src")
    
    env["PYTHONPATH"] = src_path + os.pathsep + env.get("PYTHONPATH", "")
        
    # Start the server process
    cmd = [sys.executable, "-m", "strava_mcp.server"]
    
    # Needs to be interacting via stdin/stdout
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr, # let stderr go to console for debugging
        text=True,
        env=env
    )
    
    try:
        # Helper to send request
        def send_request(method, params=None, req_id=1):
            msg = {
                "jsonrpc": "2.0",
                "method": method,
                "params": params or {},
                "id": req_id
            }
            json_line = json.dumps(msg)
            print(f"> Sending: {json_line[:100]}...")
            process.stdin.write(json_line + "\n")
            process.stdin.flush()
            
            # Read response
            # Note: Server might emit log lines on stderr, we read stdout line by line
            response_line = process.stdout.readline()
            print(f"< Received: {response_line[:100]}...")
            return json.loads(response_line)

        # 1. Initialize
        # MCP sequence: initialize -> initialized -> tools/list
        
        # Init
        init_resp = send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "smoke-test", "version": "1.0"}
        }, 1)
        
        if "result" not in init_resp:
            print("FAILED: Initialize response invalid")
            return
            
        print("Initialization successful.")
        
        # Initialized notification
        notify_msg = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {}
        }
        process.stdin.write(json.dumps(notify_msg) + "\n")
        process.stdin.flush()
        
        # 2. List Tools
        tools_resp = send_request("tools/list", {}, 2)
        tools = tools_resp.get("result", {}).get("tools", [])
        print(f"Found {len(tools)} tools: {[t['name'] for t in tools]}")
        
        if not any(t['name'] == 'list_activities' for t in tools):
            print("FAILED: list_activities tool not found")
            return

        # 3. Call Tool (list_activities)
        print("Calling list_activities...")
        call_resp = send_request("tools/call", {
            "name": "list_activities",
            "arguments": {"per_page": 2}
        }, 3)
        
        if "error" in call_resp:
            print(f"FAILED: Tool call error: {call_resp['error']}")
            return
            
        content = call_resp.get("result", {}).get("content", [])
        if content:
             text = content[0].get("text", "")
             # Parse the JSON string returned by the tool
             data = json.loads(text)
             print(f"Success! Got {len(data.get('activities', []))} activities.")
        else:
            print("No content returned.")

    except Exception as e:
        print(f"Exception during test: {e}")
    finally:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()

if __name__ == "__main__":
    run_smoke_test()
