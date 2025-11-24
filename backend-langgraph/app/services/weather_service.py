"""Weather service for fetching current and forecast weather."""
import httpx
import logging
from typing import Dict, Any, Optional
from app.config import settings
from app.models import WeatherData
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class WeatherServiceError(Exception):
    """Custom exception for weather service errors."""
    pass


class WeatherService:
    """Service for fetching weather data."""
    
    def __init__(self):
        """Initialize weather service."""
        self.api_key = settings.OPENWEATHER_API_KEY
        self.base_url = "https://api.openweathermap.org/data/2.5"
        self.geocoding_url = "https://api.openweathermap.org/geo/1.0"
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # Validate API key
        if not self.api_key or not self.api_key.strip() or self.api_key == "your_openweather_api_key_here":
            logger.warning("OpenWeatherMap API key is not configured. Please set OPENWEATHER_API_KEY in your .env file.")
            logger.warning("Weather service will fail when attempting to fetch weather data.")
        else:
            # Log API key status (masked for security)
            logger.info(f"Weather service initialized with API key: {self.api_key[:8]}...{self.api_key[-4:] if len(self.api_key) > 12 else '****'}")
    
    def _validate_api_key(self):
        """Validate that API key is configured. Raises WeatherServiceError if not."""
        if not self.api_key or not self.api_key.strip() or self.api_key == "your_openweather_api_key_here":
            raise WeatherServiceError("OpenWeatherMap API key is not configured. Please set OPENWEATHER_API_KEY in your .env file.")
    
    async def geocode_location(self, location: str) -> Dict[str, Any]:
        """
        Geocode a location name to coordinates.
        
        Args:
            location: City name
            
        Returns:
            Dictionary with latitude, longitude, and location name
            
        Raises:
            WeatherServiceError: If geocoding fails or location not found
        """
        if not location or not location.strip():
            raise WeatherServiceError("Location cannot be empty")
        
        self._validate_api_key()
        
        try:
            response = await self.client.get(
                f"{self.geocoding_url}/direct",
                params={
                    "q": location,
                    "limit": 1,
                    "appid": self.api_key
                }
            )
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                raise WeatherServiceError(f"Location '{location}' not found. Please check the spelling and try again.")
            
            return {
                "latitude": data[0]["lat"],
                "longitude": data[0]["lon"],
                "name": data[0]["name"],
                "country": data[0].get("country", "")
            }
        except httpx.HTTPStatusError as e:
            error_msg = f"Geocoding API error for '{location}': {e.response.status_code}"
            if e.response.status_code == 401:
                error_msg = "Invalid OpenWeatherMap API key. Please check your .env file and ensure OPENWEATHER_API_KEY is correct."
                logger.error(error_msg)
            elif e.response.status_code == 404:
                error_msg = f"Location '{location}' not found. Please check the spelling and try again."
            else:
                logger.error(f"{error_msg} - {e.response.text}")
            raise WeatherServiceError(error_msg) from e
        except httpx.RequestError as e:
            error_msg = f"Network error while geocoding '{location}': {str(e)}"
            logger.error(error_msg)
            raise WeatherServiceError(error_msg) from e
        except Exception as e:
            if isinstance(e, WeatherServiceError):
                raise
            error_msg = f"Unexpected error geocoding '{location}': {type(e).__name__}: {str(e)}"
            logger.error(error_msg)
            raise WeatherServiceError(error_msg) from e
    
    async def get_current_weather(self, location: str) -> WeatherData:
        """
        Get current weather for a location.
        
        Args:
            location: City name
            
        Returns:
            WeatherData object
            
        Raises:
            WeatherServiceError: If weather fetch fails
        """
        if not location or not location.strip():
            raise WeatherServiceError("Location cannot be empty")
        
        self._validate_api_key()
        
        try:
            # Geocode location
            geo_data = await self.geocode_location(location)
            lat = geo_data["latitude"]
            lon = geo_data["longitude"]
            
            # Fetch weather
            response = await self.client.get(
                f"{self.base_url}/weather",
                params={
                    "lat": lat,
                    "lon": lon,
                    "appid": self.api_key,
                    "units": "metric",
                    "lang": "ja"
                }
            )
            response.raise_for_status()
            data = response.json()
            
            # Parse weather data
            weather_data = WeatherData(
                location=geo_data["name"],
                country=geo_data.get("country", ""),
                latitude=lat,
                longitude=lon,
                temperature=round(data["main"]["temp"], 1),
                feels_like=round(data["main"]["feels_like"], 1) if "feels_like" in data["main"] else None,
                description=data["weather"][0]["description"],
                humidity=data["main"].get("humidity"),
                wind_speed=round(data["wind"]["speed"], 1) if "wind" in data and "speed" in data["wind"] else None,
                wind_direction=data["wind"].get("deg") if "wind" in data else None,
                visibility=round(data.get("visibility", 0) / 1000, 1) if data.get("visibility") else None,
                pressure=data["main"].get("pressure"),
                uv_index=None,  # Not available in free tier
                sunrise=datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M") if "sys" in data and "sunrise" in data["sys"] else None,
                sunset=datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M") if "sys" in data and "sunset" in data["sys"] else None,
            )
            
            logger.info(f"Successfully fetched weather for {location}: {weather_data.temperature}°C, {weather_data.description}")
            return weather_data
            
        except httpx.HTTPStatusError as e:
            error_msg = f"Weather API error for '{location}': {e.response.status_code}"
            if e.response.status_code == 401:
                error_msg = "Invalid OpenWeatherMap API key. Please check your .env file and ensure OPENWEATHER_API_KEY is correct."
                logger.error(error_msg)
            elif e.response.status_code == 429:
                error_msg = "OpenWeatherMap API rate limit exceeded. Please try again later."
            else:
                logger.error(f"{error_msg} - {e.response.text}")
            raise WeatherServiceError(error_msg) from e
        except httpx.RequestError as e:
            error_msg = f"Network error while fetching weather for '{location}': {str(e)}"
            logger.error(error_msg)
            raise WeatherServiceError(error_msg) from e
        except Exception as e:
            if isinstance(e, WeatherServiceError):
                raise
            error_msg = f"Unexpected error fetching weather for '{location}': {type(e).__name__}: {str(e)}"
            logger.error(error_msg)
            raise WeatherServiceError(error_msg) from e
    
    async def get_forecast(self, location: str, days: int = 5) -> Dict[str, Any]:
        """
        Get weather forecast for a location.
        
        Args:
            location: City name
            days: Number of days to forecast (max 5)
            
        Returns:
            Dictionary with forecast data
            
        Raises:
            WeatherServiceError: If forecast fetch fails
        """
        if not location or not location.strip():
            raise WeatherServiceError("Location cannot be empty")
        
        if days < 1 or days > 5:
            raise WeatherServiceError("Forecast days must be between 1 and 5")
        
        self._validate_api_key()
        
        try:
            # Geocode location
            geo_data = await self.geocode_location(location)
            lat = geo_data["latitude"]
            lon = geo_data["longitude"]
            
            # Fetch forecast
            response = await self.client.get(
                f"{self.base_url}/forecast",
                params={
                    "lat": lat,
                    "lon": lon,
                    "appid": self.api_key,
                    "units": "metric",
                    "lang": "ja",
                    "cnt": days * 8  # 8 forecasts per day (3-hour intervals)
                }
            )
            response.raise_for_status()
            data = response.json()
            
            # Parse forecast data
            forecasts = []
            for item in data.get("list", [])[:days * 8]:
                forecasts.append({
                    "datetime": item["dt_txt"],
                    "temperature": round(item["main"]["temp"], 1),
                    "description": item["weather"][0]["description"],
                    "humidity": item["main"].get("humidity"),
                    "wind_speed": round(item["wind"]["speed"], 1) if "wind" in item else None,
                    "precipitation": item.get("rain", {}).get("3h", 0) if "rain" in item else 0
                })
            
            logger.info(f"Successfully fetched forecast for {location}: {len(forecasts)} entries")
            return {
                "location": geo_data["name"],
                "country": geo_data.get("country"),
                "forecasts": forecasts
            }
            
        except httpx.HTTPStatusError as e:
            error_msg = f"Forecast API error for '{location}': {e.response.status_code}"
            if e.response.status_code == 401:
                error_msg = "Invalid OpenWeatherMap API key. Please check your .env file and ensure OPENWEATHER_API_KEY is correct."
                logger.error(error_msg)
            elif e.response.status_code == 429:
                error_msg = "OpenWeatherMap API rate limit exceeded. Please try again later."
            else:
                logger.error(f"{error_msg} - {e.response.text}")
            raise WeatherServiceError(error_msg) from e
        except httpx.RequestError as e:
            error_msg = f"Network error while fetching forecast for '{location}': {str(e)}"
            logger.error(error_msg)
            raise WeatherServiceError(error_msg) from e
        except Exception as e:
            if isinstance(e, WeatherServiceError):
                raise
            error_msg = f"Unexpected error fetching forecast for '{location}': {type(e).__name__}: {str(e)}"
            logger.error(error_msg)
            raise WeatherServiceError(error_msg) from e
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()


weather_service = WeatherService()

