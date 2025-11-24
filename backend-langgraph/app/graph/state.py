"""LangGraph state definition."""
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from app.models import Category, WeatherData


@dataclass
class AgentState:
    """State passed through the LangGraph workflow."""
    
    # Input
    user_message: str
    session_id: str
    language: str = "ja"
    category: Optional[Category] = None
    location_preference: Optional[Dict[str, Any]] = None
    
    # Extracted information
    extracted_location: Optional[str] = None
    extracted_intent: Optional[str] = None
    is_weather_query: bool = False
    is_forecast_query: bool = False
    is_historical_query: bool = False
    time_reference: Optional[str] = None  # "current", "today", "tomorrow", "future", "past", "specific_date"
    specific_date: Optional[str] = None  # For specific date queries like "15 November"
    
    # Weather data
    weather_data: Optional[WeatherData] = None
    forecast_data: Optional[Dict[str, Any]] = None
    
    # Response
    response_message: str = ""
    suggestion: Optional[str] = None
    
    # Metadata
    errors: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary."""
        # Handle weather_data - could be WeatherData object, dict, or None
        weather_dict = None
        if self.weather_data:
            if hasattr(self.weather_data, 'dict'):
                weather_dict = self.weather_data.dict()
            elif isinstance(self.weather_data, dict):
                weather_dict = self.weather_data
            else:
                # Fallback: try to convert to dict manually
                try:
                    weather_dict = {
                        "location": getattr(self.weather_data, 'location', 'Unknown'),
                        "temperature": getattr(self.weather_data, 'temperature', 0),
                        "description": getattr(self.weather_data, 'description', 'Unknown'),
                        "wind_speed": getattr(self.weather_data, 'wind_speed', None),
                        "humidity": getattr(self.weather_data, 'humidity', None),
                    }
                except:
                    weather_dict = None
        
        return {
            "user_message": self.user_message,
            "session_id": self.session_id,
            "language": self.language,
            "category": self.category.value if self.category else None,
            "extracted_location": self.extracted_location,
            "extracted_intent": self.extracted_intent,
            "is_weather_query": self.is_weather_query,
            "is_forecast_query": self.is_forecast_query,
            "is_historical_query": self.is_historical_query,
            "time_reference": self.time_reference,
            "specific_date": self.specific_date,
            "weather_data": weather_dict,
            "forecast_data": self.forecast_data,
            "response_message": self.response_message,
            "suggestion": self.suggestion,
            "errors": self.errors,
            "timestamp": self.timestamp.isoformat(),
        }

