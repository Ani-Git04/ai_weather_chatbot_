"""Category-based suggestion generation node."""
import logging
from app.graph.state import AgentState
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


async def generate_category_suggestion_node(state: AgentState) -> AgentState:
    """
    Generate category-based suggestion.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with suggestion
    """
    try:
        if not state.category:
            logger.info("No category specified, skipping suggestion generation")
            return state
        
        if not state.weather_data:
            logger.warning("No weather data available for suggestion")
            state.errors.append("Weather data required for category suggestions")
            return state
        
        logger.info(f"Generating {state.category.value} suggestion")
        
        # Prepare weather data dict
        weather_dict = {
            "location": state.weather_data.location,
            "temperature": state.weather_data.temperature,
            "description": state.weather_data.description,
            "wind_speed": state.weather_data.wind_speed,
            "humidity": state.weather_data.humidity,
            "visibility": state.weather_data.visibility,
        }
        
        # Generate category-specific suggestion
        suggestion = await llm_service.generate_category_suggestion(
            state.category.value,
            weather_dict,
            state.language
        )
        
        state.suggestion = suggestion
        logger.info(f"Suggestion generated: {suggestion[:100]}...")
        
    except Exception as e:
        logger.error(f"Error generating category suggestion: {e}")
        state.errors.append(f"Suggestion generation error: {str(e)}")
    
    return state






