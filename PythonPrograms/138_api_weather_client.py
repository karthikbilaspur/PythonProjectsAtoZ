import requests
from typing import Dict, Any, Optional
import time

class WeatherAPIClient:
    """
    Class-based client for fetching weather data from a REST API.
    Includes timeouts, retries, and structured error handling.
    """

    def __init__(self, api_key: str, base_url: str = "https://api.openweathermap.org/data/2.5"):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.params = {'appid': self.api_key, 'units': 'metric'}

    def _request(self, endpoint: str, params: Optional[Dict[str, Any]] = None,
                 max_retries: int = 3, backoff: float = 1.0) -> Dict[str, Any]:
        """Internal request handler with retry logic and error handling."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        request_params = params or {}

        for attempt in range(max_retries):
            try:
                response = self.session.get(
                    url,
                    params=request_params,
                    timeout=10
                )

                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', backoff * (2 ** attempt)))
                    time.sleep(retry_after)
                    continue

                response.raise_for_status()
                return response.json()

            except requests.exceptions.HTTPError as e:
                if response.status_code in {401, 403}:
                    raise PermissionError(f"Authentication failed: {e}") from e
                elif response.status_code == 404:
                    raise ValueError(f"Resource not found: {url}") from e
                elif attempt == max_retries - 1:
                    raise ConnectionError(f"HTTP error after {max_retries} attempts: {e}") from e

            except requests.exceptions.Timeout:
                if attempt == max_retries - 1:
                    raise TimeoutError(f"Request timed out after {max_retries} attempts")

            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise ConnectionError(f"Network error: {e}") from e

            except ValueError as e: # JSON decode error
                raise ValueError(f"Invalid JSON response from API: {e}") from e

            time.sleep(backoff * (2 ** attempt)) # Exponential backoff

        raise RuntimeError("Request failed for unknown reason")

    def get_current_weather(self, city: str) -> Dict[str, Any]:
        """Fetch current weather by city name."""
        return self._request("weather", params={"q": city})

    def get_weather_by_coords(self, lat: float, lon: float) -> Dict[str, Any]:
        """Fetch current weather by coordinates."""
        return self._request("weather", params={"lat": lat, "lon": lon})

    def get_forecast(self, city: str, days: int = 3) -> Dict[str, Any]:
        """Fetch weather forecast for specified number of days."""
        if not 1 <= days <= 5:
            raise ValueError("Days must be between 1 and 5 for free tier API")
        return self._request("forecast", params={"q": city, "cnt": days * 8})

if __name__ == "__main__":
    # Example usage
    client = WeatherAPIClient(api_key="YOUR_API_KEY")

    try:
        weather = client.get_current_weather("Shaktinagar, IN")
        print(f"Temp in Shaktinagar: {weather['main']['temp']}°C")
        print(f"Condition: {weather['weather'][0]['description']}")

    except (PermissionError, ValueError, ConnectionError, TimeoutError) as e:
        print(f"Error fetching weather: {e}")