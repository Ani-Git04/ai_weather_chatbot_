"""Data models."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class Category(str, Enum):
    """User preference categories."""
    TRAVEL = "travel"
    FASHION = "fashion"
    SPORTS = "sport"
    MUSIC = "music"
    FARMING = "farming"
    GENERAL = "general"


class WeatherRequest(BaseModel):
    """Weather query request."""
    message: str
    session_id: Optional[str] = None
    location: Optional[Dict[str, Any]] = None
    category: Optional[Category] = None
    language: str = "ja"


class WeatherData(BaseModel):
    """Weather information."""
    location: str
    country: Optional[str] = None
    latitude: float
    longitude: float
    temperature: float
    feels_like: Optional[float] = None
    description: str
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[float] = None
    visibility: Optional[float] = None
    pressure: Optional[float] = None
    uv_index: Optional[float] = None
    sunrise: Optional[str] = None
    sunset: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class ForecastData(BaseModel):
    """Forecast information."""
    location: Optional[str] = None
    country: Optional[str] = None
    forecasts: List[Dict[str, Any]] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Chat response."""
    message: str
    weather_data: Optional[Dict[str, Any]] = None  # Allow dict for flexibility
    forecast_data: Optional[Dict[str, Any]] = None  # Allow dict for flexibility
    suggestion: Optional[str] = None
    category: Optional[Category] = None
    session_id: str
    timestamp: Optional[datetime] = Field(default_factory=datetime.now)


class SuggestionRequest(BaseModel):
    """Category-based suggestion request."""
    category: Category
    location: Optional[Dict[str, Any]] = None
    weather_data: Optional[WeatherData] = None
    language: str = "ja"
    session_id: Optional[str] = None


class RegisterRequest(BaseModel):
    """User registration request."""
    username: Optional[str] = None
    email: str
    password: str
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class LoginRequest(BaseModel):
    """User login request."""
    email: str
    password: str
    username: Optional[str] = None


class SessionRequest(BaseModel):
    """Chat session creation request."""
    userId: Optional[str] = "anonymous"
    preferences: Optional[Dict[str, Any]] = None

