"""Weather skill using Open-Meteo (free, no API key needed)."""

import json
import urllib.parse
import urllib.request

import config

# Open-Meteo weather codes -> words JARVIS can say
CONDITIONS = {
    0: "clear skies", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain", 71: "light snow", 73: "snow",
    75: "heavy snow", 80: "rain showers", 81: "rain showers", 82: "heavy rain showers",
    95: "thunderstorms", 96: "thunderstorms with hail", 99: "thunderstorms with hail",
}


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


def get_weather(city: str = "") -> str:
    """Current weather and today's high and low for a city."""
    city = (city or config.DEFAULT_CITY).strip()
    if not city:
        return "Which city should I check the weather for?"
    try:
        places = _get_json("https://geocoding-api.open-meteo.com/v1/search?count=1&name="
                           + urllib.parse.quote(city)).get("results")
        if not places:
            return f"I couldn't find a place called {city}."
        place = places[0]
        data = _get_json(
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={place['latitude']}&longitude={place['longitude']}"
            "&current=temperature_2m,weather_code"
            "&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=1"
        )
    except OSError:
        return "I couldn't reach the weather service. Check the internet connection."

    now = data["current"]
    sky = CONDITIONS.get(now["weather_code"], "mixed weather")
    high = round(data["daily"]["temperature_2m_max"][0])
    low = round(data["daily"]["temperature_2m_min"][0])
    return (f"It's {round(now['temperature_2m'])} degrees with {sky} in {place['name']}. "
            f"Today's high is {high} and the low is {low}.")


if __name__ == "__main__":
    print(get_weather("London"))
