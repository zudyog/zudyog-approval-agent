"""Tools the agent can call. Plain Python functions: the docstring tells the model when to use each one.

Some tools only read (safe). Some change the world (risky). The agent asks you before it runs a risky one."""
import httpx

# Open-Meteo (https://open-meteo.com): free for non-commercial use, no API key. Weather data under CC BY 4.0.
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OUTBOX = "outbox.txt"


def fetch_json(url, params):
    response = httpx.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def get_weather(city: str) -> str:
    """Get the current temperature in Celsius for a city."""
    try:
        found = fetch_json(GEOCODE_URL, {"name": city, "count": 10, "language": "en", "format": "json"})
        # the search also returns near matches ("Goa" finds Genoa), so only accept the exact name
        places = [p for p in found.get("results", []) if p["name"].casefold() == city.strip().casefold()]
        if not places:
            return f"No city found with the name {city}."
        place = places[0]
        data = fetch_json(FORECAST_URL, {"latitude": place["latitude"], "longitude": place["longitude"], "current": "temperature_2m"})
        temp = data["current"]["temperature_2m"]
    except (httpx.HTTPError, ValueError, KeyError) as error:
        return f"Could not get the weather: {error}"
    where = ", ".join(p for p in (place["name"], place.get("admin1"), place.get("country")) if p)
    return f"{where}: {temp} C"


def send_email(to: str, subject: str, body: str) -> str:
    """Send an email. Use this only when the user asks you to send a message to someone."""
    # Demo only: nothing is really sent. The "email" is added to a file called outbox.txt.
    with open(OUTBOX, "a", encoding="utf-8") as f:
        f.write(f"To: {to}\nSubject: {subject}\n{body}\n---\n")
    return f"Email sent to {to}."


TOOLS = [get_weather, send_email]
AVAILABLE = {t.__name__: t for t in TOOLS}
NEEDS_APPROVAL = {"send_email"}  # tools that change something: a person must say yes first
