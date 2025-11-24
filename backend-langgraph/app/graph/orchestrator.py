"""LangGraph orchestrator."""
import logging
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from app.graph.state import AgentState
from app.graph.nodes.query_understanding import understand_query_node
from app.graph.nodes.weather_fetch import fetch_weather_node
from app.graph.nodes.response_generation import generate_response_node
from app.graph.nodes.category_suggestion import generate_category_suggestion_node

logger = logging.getLogger(__name__)


class WeatherChatbotOrchestrator:
    """Orchestrator for weather chatbot workflow."""
    
    def __init__(self):
        """Initialize orchestrator."""
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow.
        
        Returns:
            Compiled graph
        """
        # Create graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("understand_query", understand_query_node)
        workflow.add_node("fetch_weather", fetch_weather_node)
        workflow.add_node("generate_response", generate_response_node)
        workflow.add_node("generate_suggestion", generate_category_suggestion_node)
        
        # Define workflow
        workflow.set_entry_point("understand_query")
        workflow.add_edge("understand_query", "fetch_weather")
        workflow.add_edge("fetch_weather", "generate_response")
        
        # Conditional edge: generate suggestion if category is specified
        def should_generate_suggestion(state) -> str:
            # Handle both AgentState and dict
            if isinstance(state, dict):
                category = state.get("category")
            else:
                category = state.category
            return "generate_suggestion" if category else "end"
        
        workflow.add_conditional_edges(
            "generate_response",
            should_generate_suggestion,
            {
                "generate_suggestion": "generate_suggestion",
                "end": END
            }
        )
        workflow.add_edge("generate_suggestion", END)
        
        # Compile graph
        return workflow.compile()
    
    async def process_query(
        self,
        message: str,
        session_id: str,
        language: str = "ja",
        category: str = None,
        location: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Process a user query through the workflow.
        
        Args:
            message: User's message
            session_id: Session ID
            language: Language code
            category: Optional category for suggestions
            location: Optional location preference
            
        Returns:
            Response dictionary
        """
        try:
            # Create initial state
            from app.models import Category
            initial_state = AgentState(
                user_message=message,
                session_id=session_id,
                language=language,
                category=Category(category) if category else None,
                location_preference=location
            )
            
            # Run graph - LangGraph returns a dict when using dataclass states
            final_state_dict = await self.graph.ainvoke(initial_state)
            
            # Convert weather_data if it's a WeatherData object
            if final_state_dict.get("weather_data"):
                weather_data = final_state_dict["weather_data"]
                if hasattr(weather_data, 'dict'):
                    # It's a Pydantic model
                    final_state_dict["weather_data"] = weather_data.dict()
                elif hasattr(weather_data, '__dict__') and not isinstance(weather_data, dict):
                    # It's a dataclass or regular object
                    final_state_dict["weather_data"] = {
                        "location": getattr(weather_data, 'location', None),
                        "country": getattr(weather_data, 'country', None),
                        "latitude": getattr(weather_data, 'latitude', None),
                        "longitude": getattr(weather_data, 'longitude', None),
                        "temperature": getattr(weather_data, 'temperature', None),
                        "feels_like": getattr(weather_data, 'feels_like', None),
                        "description": getattr(weather_data, 'description', None),
                        "humidity": getattr(weather_data, 'humidity', None),
                        "wind_speed": getattr(weather_data, 'wind_speed', None),
                        "wind_direction": getattr(weather_data, 'wind_direction', None),
                        "visibility": getattr(weather_data, 'visibility', None),
                        "pressure": getattr(weather_data, 'pressure', None),
                        "uv_index": getattr(weather_data, 'uv_index', None),
                        "sunrise": getattr(weather_data, 'sunrise', None),
                        "sunset": getattr(weather_data, 'sunset', None),
                    }
            
            # Convert category if it's a Category enum
            if final_state_dict.get("category") and hasattr(final_state_dict["category"], 'value'):
                final_state_dict["category"] = final_state_dict["category"].value
            
            # Convert timestamp if it's a datetime object
            if final_state_dict.get("timestamp") and hasattr(final_state_dict["timestamp"], 'isoformat'):
                final_state_dict["timestamp"] = final_state_dict["timestamp"].isoformat()
            
            return final_state_dict
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                "response_message": f"Error processing query: {str(e)}",
                "errors": [str(e)],
                "session_id": session_id
            }


orchestrator = WeatherChatbotOrchestrator()

