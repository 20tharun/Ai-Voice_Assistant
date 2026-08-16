"""
tools.py
--------
Plain Python functions the assistant can call.

With the Gemini API, you don't need to hand-write a JSON schema like with
Claude — Gemini reads the function name, its type hints, and its docstring
to figure out automatically what the tool does and what arguments it needs.
So to add a new tool: just write a normal, well-documented Python function
below and add it to the ALL_TOOLS list at the bottom.
"""

import httpx
from datetime import datetime

# ---------------------------------------------------------------------------
# In-memory storage (resets when the server restarts).
# Swap this for a real database later if you want persistence.
# ---------------------------------------------------------------------------
TODO_LIST: list[str] = []
NOTES: list[str] = []


def get_weather(city: str) -> str:
    """Get the current weather for a given city.

    Args:
        city: The name of the city, e.g. "Coimbatore".
    """
    try:
        geo = httpx.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10,
        ).json()

        if not geo.get("results"):
            return f"Sorry, I couldn't find a place called '{city}'."

        place = geo["results"][0]
        lat, lon = place["latitude"], place["longitude"]
        display_name = f"{place['name']}, {place.get('country', '')}"

        weather = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current_weather": True},
            timeout=10,
        ).json()

        cw = weather["current_weather"]
        return (
            f"Current weather in {display_name}: {cw['temperature']}°C, "
            f"wind speed {cw['windspeed']} km/h."
        )
    except Exception as e:
        return f"Sorry, I couldn't fetch the weather right now ({e})."


def calculator(expression: str) -> str:
    """Evaluate a basic math expression (add, subtract, multiply, divide).

    Args:
        expression: A math expression as a string, e.g. "12 * (4 + 3)".
    """
    allowed_chars = set("0123456789+-*/(). ")
    if not set(expression) <= allowed_chars:
        return "I can only calculate basic math expressions (numbers and + - * / ( ))."
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"{expression} = {result}"
    except Exception:
        return "Sorry, that expression didn't compute correctly."


def get_current_time() -> str:
    """Get the current date and time."""
    now = datetime.now().strftime("%A, %d %B %Y, %I:%M %p")
    return f"The current time is {now}."


def add_todo(item: str) -> str:
    """Add a new item to the user's to-do list.

    Args:
        item: The task text to add, e.g. "buy groceries".
    """
    TODO_LIST.append(item)
    return f"Added '{item}' to your to-do list. You now have {len(TODO_LIST)} item(s)."


def list_todos() -> str:
    """List all items currently on the user's to-do list."""
    if not TODO_LIST:
        return "Your to-do list is empty."
    items = "; ".join(f"{i+1}. {t}" for i, t in enumerate(TODO_LIST))
    return f"Your to-do list: {items}"


def remove_todo(item_number: int) -> str:
    """Remove an item from the to-do list by its number.

    Args:
        item_number: The 1-based item number to remove, as shown by list_todos.
    """
    try:
        removed = TODO_LIST.pop(item_number - 1)
        return f"Removed '{removed}' from your to-do list."
    except (IndexError, TypeError):
        return "I couldn't find that item number on your to-do list."


def add_note(note: str) -> str:
    """Save a short note or reminder for the user.

    Args:
        note: The note text to save.
    """
    NOTES.append(note)
    return f"Saved your note. You now have {len(NOTES)} note(s)."


def list_notes() -> str:
    """List all saved notes."""
    if not NOTES:
        return "You don't have any saved notes."
    items = "; ".join(f"{i+1}. {n}" for i, n in enumerate(NOTES))
    return f"Your notes: {items}"


# Gemini reads this list of plain functions directly — no manual schema needed.
ALL_TOOLS = [
    get_weather,
    calculator,
    get_current_time,
    add_todo,
    list_todos,
    remove_todo,
    add_note,
    list_notes,
]
