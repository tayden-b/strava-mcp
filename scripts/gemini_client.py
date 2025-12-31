
import asyncio
import os
import sys
import google.generativeai as genai
from google.generativeai.types import FunctionDeclaration, Tool

# Add src to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from strava_mcp.config import Config
from strava_mcp.strava_client import StravaClient

# Initialize Client
client = StravaClient()

# --- Tool Wrappers ---
# Gemini SDK supports function calling. We wrap our async client methods.
# For simplicity in this script, we'll run them synchronously using asyncio.run 
# logic inside the tool, or use the async capabilities if strictly available.
# Actually, the easiest way for a script is to define sync wrappers that run the async code.

def _run_async(coro):
    return asyncio.run(coro)

def list_my_activities(limit: int = 10):
    """List recent activities from Strava.
    
    Args:
        limit: Number of activities to return (default 10).
    """
    # We create a new client/loop context or reuse. 
    # Since asyncio.run creates a new loop, we just call the client method.
    # Note: Client uses httpx.AsyncClient context managers inside methods? 
    # No, we implemented it to use `async with httpx.AsyncClient()` inside the method.
    # So this is safe.
    activities = _run_async(client.async_list_activities(limit=limit))
    return activities

def get_my_profile():
    """Get the authenticated athlete's profile."""
    return _run_async(client.async_get_athlete())

def get_activity_details(activity_id: int):
    """Get detailed information about a specific activity.
    
    Args:
        activity_id: The ID of the activity.
    """
    return _run_async(client.async_get_activity(activity_id))

def get_weekly_summary(week_start: str):
    """Get a summary of activity for a given week.
    
    Args:
        week_start: The start date of the week in YYYY-MM-DD format (Monday).
    """
    # We need to replicate the aggregation logic from server.py or import it.
    # For this client script, let's just expose the raw list ability and let Gemini summarize,
    # OR we can import the logic. 
    # Let's keep it simple: Let Gemini summarize the list results for now.
    # Or better, let's just limit to the core tools above.
    pass

# Collection of tools
tools_list = [list_my_activities, get_my_profile, get_activity_details]

async def main():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not set.")
        return

    genai.configure(api_key=api_key)

    # Use a model that supports tools
    model = genai.GenerativeModel(
        model_name='gemini-2.0-flash-exp', # Or gemini-1.5-flash
        tools=tools_list
    )

    # Start chat
    chat = model.start_chat(enable_automatic_function_calling=True)

    print("\n---------------------------------------------------------")
    print("🏃‍♂️ Gemini Strava Client Initialized 🏃‍♂️")
    print("You can ask questions like:")
    print("  - 'Who am I?'")
    print("  - 'List my last 5 runs'")
    print("  - 'How far did I run in my last activity?'")
    print("---------------------------------------------------------")
    print("Type 'quit' or 'exit' to stop.\n")

    while True:
        user_input = input("You: ")
        if user_input.lower() in ['quit', 'exit']:
            break
        
        try:
            # We use sendMessage (sync) which handles the Automatic Function Calling loop
            # The SDK will verify the tool calls by executing our python functions above
            response = chat.send_message(user_input)
            print(f"Gemini: {response.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    # Since our tool wrappers use asyncio.run(), we shouldn't run main() inside an existing loop
    # if we can avoid it. But main() itself is async here purely for style, 
    # actually better to make main sync to avoid nesting loops issues with the wrappers.
    # Let's fix the structure:
    # We will make main() synchronous.
    pass

def main_sync():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not set.")
        return

    genai.configure(api_key=api_key)
    
    # Check for dry run
    if Config.DRY_RUN:
        print("⚠️  Running in DRY RUN mode (Mock Data) ⚠️")

    model = genai.GenerativeModel(
        model_name='gemini-1.5-flash', 
        tools=tools_list
    )

    chat = model.start_chat(enable_automatic_function_calling=True)

    print("\n---------------------------------------------------------")
    print("🏃‍♂️ Gemini Strava Client Initialized")
    print("---------------------------------------------------------")
    
    while True:
        try:
            user_input = input("\nYou: ")
            if user_input.lower() in ['quit', 'exit']:
                break
            
            print("Gemini is thinking...", end="\r")
            response = chat.send_message(user_input)
            print(f"Gemini: {response.text}")
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"\nError: {e}")

if __name__ == "__main__":
    main_sync()
