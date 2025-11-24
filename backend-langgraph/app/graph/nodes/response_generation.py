"""Response generation node."""
import logging
from app.graph.state import AgentState
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


async def generate_response_node(state: AgentState) -> AgentState:
    """
    Generate response message.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with response message
    """
    try:
        logger.info("Generating response")
        
        # Prepare weather data dict
        weather_dict = None
        if state.weather_data:
            weather_dict = {
                "location": state.weather_data.location,
                "temperature": state.weather_data.temperature,
                "description": state.weather_data.description,
                "wind_speed": state.weather_data.wind_speed,
                "humidity": state.weather_data.humidity,
                "visibility": state.weather_data.visibility,
                "feels_like": state.weather_data.feels_like,
                "sunrise": state.weather_data.sunrise,
                "sunset": state.weather_data.sunset,
            }
        
        # For forecast queries, prioritize forecast data
        # If it's a forecast query but no forecast data, log warning
        if state.is_forecast_query and not state.forecast_data:
            logger.warning("Forecast query detected but no forecast data available")
        
        # Generate response - pass all context so LLM can answer intelligently
        response = await llm_service.generate_response(
            state.user_message,
            weather_dict,
            state.forecast_data,
            state.language,
            time_reference=state.time_reference,
            is_forecast_query=state.is_forecast_query,
            is_historical_query=state.is_historical_query,
            specific_date=state.specific_date,
            location=state.extracted_location
        )
        
        state.response_message = response
        logger.info(f"Response generated: {response[:100]}...")
        
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        state.errors.append(f"Response generation error: {str(e)}")
        
        # If there are errors from weather fetch, include them in the response
        if state.errors:
            error_messages = "; ".join(state.errors)
            state.response_message = f"I encountered an error while processing your request: {error_messages}. Please check your API keys and try again."
        else:
            state.response_message = "I encountered an error while generating a response. Please try again."
    
    return state

