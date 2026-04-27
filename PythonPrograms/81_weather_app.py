#!/usr/bin/env python3
"""
Weather App - Current weather + 5 day forecast using OpenWeather API
Uses requests library. Run: python weather_app.py
"""

import requests
import json
import sys
import datetime
import os
from typing import Dict, Any, Optional, List

# Config
API_KEY = os.getenv("OPENWEATHER_API_KEY", "YOUR_API_KEY_HERE")
BASE_URL = "https://api.openweathermap.org/data/2.5"
GEO_URL = "http://api.openweathermap.org/geo/1.0"
UNITS = "metric" # metric for C, imperial for F
LANG = "en"

# ASCII weather icons
WEATHER_ICONS = {
    "Clear": "☀️",
    "Clouds": "☁️",
    "Rain": "🌧️",
    "Drizzle": "🌦️",
    "Thunderstorm": "⛈️",
    "Snow": "❄️",
    "Mist": "🌫️",
    "Smoke": "🌫️",
    "Haze": "🌫️",
    "Dust": "🌫️",
    "Fog": "🌫️",
    "Sand": "🌫️",
    "Ash": "🌫️",
    "Squall": "💨",
    "Tornado": "🌪️"
}

class WeatherAPIError(Exception):
    """Custom exception for API errors"""
    pass

def check_api_key() -> bool:
    """Validate that API key is set"""
    if API_KEY == "YOUR_API_KEY_HERE" or not API_KEY:
        print("Error: OpenWeather API key not set.")
        print("Set OPENWEATHER_API_KEY env variable or edit API_KEY in the script.")
        print("Get a free key at: https://openweathermap.org/api")
        return False
    return True

def make_request(url: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Make HTTP request to OpenWeather API with error handling"""
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        # OpenWeather returns cod as str or int
        if str(data.get("cod")) not in ("200", "0"):
            raise WeatherAPIError(f"API Error: {data.get('message', 'Unknown error')}")
        return data

    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            raise WeatherAPIError("Invalid API key. Check your OpenWeather API key.") from e
        elif response.status_code == 404:
            raise WeatherAPIError("City not found. Check the spelling.") from e
        else:
            raise WeatherAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise WeatherAPIError("Connection error. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise WeatherAPIError("Request timed out. Try again later.")
    except requests.exceptions.RequestException as e:
        raise WeatherAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise WeatherAPIError("Failed to parse API response.")

def get_coordinates(city: str) -> Optional[Dict[str, float]]:
    """Get lat/lon for a city name using Geocoding API"""
    params = {
        "q": city,
        "limit": 1,
        "appid": API_KEY
    }
    url = f"{GEO_URL}/direct"
    try:
        data = make_request(url, params)
        if not data:
            return None
        return {
            "lat": data[0]["lat"],
            "lon": data[0]["lon"],
            "name": data[0]["name"],
            "country": data[0].get("country", ""),
            "state": data[0].get("state", "")
        }
    except (WeatherAPIError, IndexError, KeyError):
        return None

def get_current_weather(city: str) -> Dict[str, Any]:
    """Fetch current weather for a city"""
    coords = get_coordinates(city)
    if not coords:
        raise WeatherAPIError(f"Could not find coordinates for '{city}'")

    params = {
        "lat": coords["lat"],
        "lon": coords["lon"],
        "appid": API_KEY,
        "units": UNITS,
        "lang": LANG
    }
    url = f"{BASE_URL}/weather"
    data = make_request(url, params)
    data["geo"] = coords # attach geo info for display
    return data

def get_forecast(city: str) -> Dict[str, Any]:
    """Fetch 5 day / 3 hour forecast for a city"""
    coords = get_coordinates(city)
    if not coords:
        raise WeatherAPIError(f"Could not find coordinates for '{city}'")

    params = {
        "lat": coords["lat"],
        "lon": coords["lon"],
        "appid": API_KEY,
        "units": UNITS,
        "lang": LANG
    }
    url = f"{BASE_URL}/forecast"
    data = make_request(url, params)
    data["geo"] = coords
    return data

def format_temp(temp: float) -> str:
    """Format temperature with unit"""
    unit = "°C" if UNITS == "metric" else "°F"
    return f"{temp:.1f}{unit}"

def format_wind(speed: float, deg: int) -> str:
    """Format wind speed and direction"""
    unit = "m/s" if UNITS == "metric" else "mph"
    directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    idx = int((deg + 11.25) / 22.5) % 16
    return f"{speed:.1f} {unit} {directions[idx]}"

def get_icon(main: str) -> str:
    """Get ASCII icon for weather condition"""
    return WEATHER_ICONS.get(main, "🌡️")

def display_current_weather(data: Dict[str, Any]) -> None:
    """Pretty print current weather data"""
    geo = data["geo"]
    weather = data["weather"][0]
    main = data["main"]
    wind = data["wind"]
    sys_data = data["sys"]
    clouds = data["clouds"]

    city_str = f"{geo['name']}, {geo['state'] + ', ' if geo['state'] else ''}{geo['country']}"
    local_time = datetime.datetime.fromtimestamp(data["dt"]).strftime("%Y-%m-%d %H:%M")
    sunrise = datetime.datetime.fromtimestamp(sys_data["sunrise"]).strftime("%H:%M")
    sunset = datetime.datetime.fromtimestamp(sys_data["sunset"]).strftime("%H:%M")

    print("\n" + "=" * 60)
    print(f"Current Weather for {city_str}")
    print(f"Local time: {local_time}")
    print("=" * 60)
    print(f"{get_icon(weather['main'])} {weather['main']} - {weather['description'].title()}")
    print(f"Temperature : {format_temp(main['temp'])} | Feels like: {format_temp(main['feels_like'])}")
    print(f"Min / Max : {format_temp(main['temp_min'])} / {format_temp(main['temp_max'])}")
    print(f"Humidity : {main['humidity']}% | Pressure: {main['pressure']} hPa")
    print(f"Cloudiness : {clouds['all']}%")
    print(f"Wind : {format_wind(wind['speed'], wind.get('deg', 0))}")
    print(f"Visibility : {data.get('visibility', 0) / 1000:.1f} km")
    print(f"Sunrise : {sunrise} | Sunset: {sunset}")
    print("=" * 60 + "\n")

def display_forecast(data: Dict[str, Any], days: int = 5) -> None:
    """Pretty print forecast, grouped by day"""
    geo = data["geo"]
    city_str = f"{geo['name']}, {geo['state'] + ', ' if geo['state'] else ''}{geo['country']}"

    print("\n" + "=" * 60)
    print(f"{days}-Day Forecast for {city_str}")
    print("=" * 60)

    # Group by date
    daily_data: Dict[str, List[Dict]] = {}
    for item in data["list"]:
        date = datetime.datetime.fromtimestamp(item["dt"]).strftime("%Y-%m-%d")
        daily_data.setdefault(date, []).append(item)

    count = 0
    for date, items in daily_data.items():
        if count >= days:
            break
        temps = [i["main"]["temp"] for i in items]
        min_temp, max_temp = min(temps), max(temps)
        # Use midday weather if available, else first
        midday = next((i for i in items if "12:00:00" in i["dt_txt"]), items[0])
        weather = midday["weather"][0]
        date_obj = datetime.datetime.strptime(date, "%Y-%m-%d")

        print(f"{date_obj.strftime('%a, %b %d')} {get_icon(weather['main'])} "
              f"{weather['description'].title():<20} "
              f"{format_temp(min_temp)} - {format_temp(max_temp)}")
        count += 1
    print("=" * 60 + "\n")

def run_cli() -> None:
    """Main CLI loop"""
    if not check_api_key():
        sys.exit(1)

    print("Weather App - OpenWeather API + requests")
    print(f"Units: {'Celsius' if UNITS == 'metric' else 'Fahrenheit'}")

    while True:
        print("\nOptions:")
        print("1. Current weather")
        print("2. 5-day forecast")
        print("3. Both current + forecast")
        print("4. Change units")
        print("5. Exit")
        choice = input("\nSelect option [1-5]: ").strip()

        if choice == "5":
            print("Goodbye!")
            break

        if choice == "4":
            global UNITS
            UNITS = "imperial" if UNITS == "metric" else "metric"
            print(f"Switched to {'Fahrenheit' if UNITS == 'imperial' else 'Celsius'}")
            continue

        if choice not in ("1", "2", "3"):
            print("Invalid choice. Try again.")
            continue

        city = input("Enter city name: ").strip()
        if not city:
            print("City name cannot be empty.")
            continue

        try:
            if choice in ("1", "3"):
                current = get_current_weather(city)
                display_current_weather(current)
            if choice in ("2", "3"):
                forecast = get_forecast(city)
                display_forecast(forecast)

        except WeatherAPIError as e:
            print(f"\nError: {e}\n")
        except KeyboardInterrupt:
            print("\nOperation cancelled.")
        except Exception as e:
            print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    run_cli()