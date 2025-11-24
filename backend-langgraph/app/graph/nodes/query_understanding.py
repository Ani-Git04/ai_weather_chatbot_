"""Query understanding node."""
import logging
from app.graph.state import AgentState
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


async def understand_query_node(state: AgentState) -> AgentState:
    """
    Understand user query and extract information.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with extracted information
    """
    try:
        logger.info(f"Understanding query: {state.user_message}")
        
        # Use LLM to understand the query
        understanding = await llm_service.understand_query(
            state.user_message,
            state.language
        )
        
        # Update state with extracted information
        state.extracted_location = understanding.get("location")
        state.extracted_intent = understanding.get("intent")
        state.is_weather_query = understanding.get("is_weather_query", False)
        state.is_forecast_query = understanding.get("is_forecast_query", False)
        state.is_historical_query = understanding.get("is_historical_query", False)
        state.time_reference = understanding.get("time_reference")
        
        # Extract specific date if mentioned
        if state.time_reference == "specific_date" or state.is_historical_query:
            # Try to extract date from message
            import re
            date_patterns = [
                r'\b(\d{1,2})\s+(november|december|january|february|march|april|may|june|july|august|september|october|nov|dec|jan|feb|mar|apr|may|jun|jul|aug|sep|oct)\b',
                r'\b(november|december|january|february|march|april|may|june|july|august|september|october)\s+(\d{1,2})\b',
            ]
            for pattern in date_patterns:
                match = re.search(pattern, state.user_message.lower())
                if match:
                    state.specific_date = match.group(0)
                    break
        
        # Use location preference if no location extracted
        if not state.extracted_location and state.location_preference:
            if isinstance(state.location_preference, dict):
                state.extracted_location = state.location_preference.get("city")
            else:
                state.extracted_location = str(state.location_preference)
        
        # If it's a weather query but no location, mark it as weather query anyway
        # The weather fetch node will use a default location
        if state.is_weather_query and not state.extracted_location:
            logger.info("Weather query detected but no location - will use default location")
        
        logger.info(f"Extracted location: {state.extracted_location}, intent: {state.extracted_intent}")
        
    except Exception as e:
        logger.error(f"Error in query understanding: {e}")
        state.errors.append(f"Query understanding error: {str(e)}")
    
    return state

