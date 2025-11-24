"""Weather fetching node."""
import logging
from app.graph.state import AgentState
from app.services.weather_service import weather_service, WeatherServiceError

logger = logging.getLogger(__name__)


async def fetch_weather_node(state: AgentState) -> AgentState:
    """
    Fetch weather data based on extracted location.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with weather data
    """
    try:
        # Determine location to use
        location = state.extracted_location
        if not location:
            if state.location_preference:
                if isinstance(state.location_preference, dict):
                    location = state.location_preference.get("city")
                else:
                    location = str(state.location_preference)
        
        if not location:
            error_msg = "No location specified. Please provide a location name (e.g., 'Tokyo', 'New York')."
            logger.error(error_msg)
            state.errors.append(error_msg)
            return state
        
        logger.info(f"Fetching weather for: {location}")
        
        # ALWAYS fetch current weather if location is available - provides context for any query
        if location:
            try:
                state.weather_data = await weather_service.get_current_weather(location)
                logger.info(f"Current weather fetched: {state.weather_data.temperature}°C, {state.weather_data.description}")
            except WeatherServiceError as e:
                error_msg = str(e)
                logger.error(f"Weather fetch error for {location}: {error_msg}")
                state.errors.append(error_msg)
                return state
        
        # Fetch forecast if requested OR if time_reference indicates future
        should_fetch_forecast = (
            state.is_forecast_query or 
            state.time_reference in ["tomorrow", "future", "specific_date"] or
            state.specific_date is not None or
            "predict" in state.user_message.lower() or
            "next day" in state.user_message.lower() or
            "tomorrow" in state.user_message.lower() or
            "will it" in state.user_message.lower() or
            "upcoming" in state.user_message.lower()
        )
        
        if should_fetch_forecast:
            try:
                forecast = await weather_service.get_forecast(location, days=5)
                state.forecast_data = forecast
                state.is_forecast_query = True  # Ensure flag is set
                logger.info(f"Forecast fetched: {len(forecast.get('forecasts', []))} entries")
            except WeatherServiceError as e:
                error_msg = f"Forecast fetch error: {str(e)}"
                logger.error(error_msg)
                state.errors.append(error_msg)
                # Don't return here - we might still have current weather data
        
        # Handle historical weather queries
        if state.is_historical_query or state.time_reference == "past":
            # OpenWeatherMap free tier doesn't support historical data
            # But we can provide information about this limitation
            logger.info("Historical weather query detected - OpenWeatherMap free tier doesn't support historical data")
            state.errors.append("Historical weather data is not available in the free tier. Please use forecast for future dates.")
        
    except WeatherServiceError as e:
        error_msg = f"Weather service error: {str(e)}"
        logger.error(error_msg)
        state.errors.append(error_msg)
    except Exception as e:
        error_msg = f"Unexpected error fetching weather: {type(e).__name__}: {str(e)}"
        logger.error(error_msg)
        state.errors.append(error_msg)
    
    return state

