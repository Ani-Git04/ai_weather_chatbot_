"""FastAPI main application."""
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.models import (
    WeatherRequest, ChatResponse, SuggestionRequest,
    RegisterRequest, LoginRequest, SessionRequest
)
from app.graph.orchestrator import orchestrator
import uvicorn

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="AI Weather Chatbot API",
    description="LangGraph-based weather chatbot with category suggestions",
    version="1.0.0"
)

# CORS middleware - Allow all origins for now
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for deployed frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "AI Weather Chatbot API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


# ============================================
# Auth Endpoints (Simplified for compatibility)
# ============================================

@app.get("/api/auth/profile")
async def get_profile():
    """Get user profile (simplified - returns default user)."""
    return {
        "success": True,
        "data": {
            "user": {
                "_id": "default",
                "username": "user",
                "email": "user@example.com",
                "preferences": {
                    "theme": "travel",
                    "language": "ja",
                    "location": {
                        "city": "Tokyo",
                        "country": "JP"
                    }
                }
            }
        }
    }


@app.post("/api/auth/register")
async def register(user_data: RegisterRequest):
    """Register new user (simplified - returns success)."""
    return {
        "success": True,
        "data": {
            "user": {
                "_id": "default",
                "username": user_data.username or user_data.email.split("@")[0],
                "email": user_data.email,
                "firstName": user_data.firstName,
                "lastName": user_data.lastName,
                "preferences": user_data.preferences or {
                    "theme": "travel",
                    "language": "ja",
                    "location": {"city": "Tokyo", "country": "JP"}
                }
            },
            "token": "mock-token-for-development"
        }
    }


@app.post("/api/auth/login")
async def login(credentials: LoginRequest):
    """Login user (simplified - returns success)."""
    return {
        "success": True,
        "data": {
            "user": {
                "_id": "default",
                "username": credentials.username or credentials.email.split("@")[0],
                "email": credentials.email,
                "preferences": {
                    "theme": "travel",
                    "language": "ja",
                    "location": {
                        "city": "Tokyo",
                        "country": "JP"
                    }
                }
            },
            "token": "mock-token-for-development"
        }
    }


# ============================================
# Session Endpoints
# ============================================

@app.post("/api/chat/session")
async def create_session(session_data: SessionRequest):
    """Create a new chat session."""
    import uuid
    from datetime import datetime
    
    session_id = str(uuid.uuid4())
    
    return {
        "success": True,
        "data": {
            "sessionId": session_id,
            "chat": {
                "sessionId": session_id,
                "preferences": session_data.preferences or {
                    "theme": "travel",
                    "language": "ja",
                    "location": {"city": "Tokyo", "country": "JP"}
                },
                "createdAt": datetime.now().isoformat()
            }
        }
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: WeatherRequest):
    """
    Process a chat message and return response.
    
    Args:
        request: Chat request with message and optional parameters
        
    Returns:
        Chat response with weather data and suggestions
    """
    try:
        logger.info(f"Processing chat request: {request.message}")
        
        # Process through orchestrator
        result = await orchestrator.process_query(
            message=request.message,
            session_id=request.session_id or "default",
            language=request.language,
            category=request.category.value if request.category else None,
            location=request.location
        )
        
        # Build response - weather_data and forecast_data are already dicts from to_dict()
        response = ChatResponse(
            message=result.get("response_message", "リクエストを処理できませんでした。"),
            weather_data=result.get("weather_data"),  # Already a dict from to_dict()
            forecast_data=result.get("forecast_data"),  # Already a dict
            suggestion=result.get("suggestion"),
            category=request.category,
            session_id=result.get("session_id", request.session_id or "default")
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# Weather Endpoints
# ============================================

@app.get("/api/weather/current/{city}")
async def get_current_weather(city: str, country: str = None):
    """Get current weather for a city."""
    try:
        from app.services.weather_service import weather_service, WeatherServiceError
        weather_data = await weather_service.get_current_weather(city)
        
        # Convert to format expected by frontend
        return {
            "location": {
                "name": weather_data.location,
                "country": weather_data.country
            },
            "current": {
                "temperature": weather_data.temperature,
                "description": weather_data.description,
                "humidity": weather_data.humidity,
                "windSpeed": weather_data.wind_speed,
                "visibility": weather_data.visibility * 1000 if weather_data.visibility else None,
                "feelsLike": weather_data.feels_like,
                "sunrise": weather_data.sunrise,
                "sunset": weather_data.sunset
            }
        }
    except WeatherServiceError as e:
        logger.error(f"Weather service error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error fetching weather: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# ============================================
# Preferences Endpoints
# ============================================

@app.put("/api/chat/preferences/{session_id}")
async def update_preferences(session_id: str, preferences: dict):
    """Update chat session preferences."""
    # Simplified - just return success
    return {
        "success": True,
        "data": {
            "sessionId": session_id,
            "preferences": preferences
        }
    }


@app.post("/api/suggestions")
async def get_suggestion(request: SuggestionRequest):
    """
    Get category-based suggestion.
    
    Args:
        request: Suggestion request with category and optional weather data
        
    Returns:
        Suggestion response
    """
    try:
        logger.info(f"Generating {request.category.value} suggestion")
        
        # If weather data not provided, fetch it
        weather_data = request.weather_data
        if not weather_data and request.location:
            from app.services.weather_service import weather_service, WeatherServiceError
            location_name = request.location.get("city") if isinstance(request.location, dict) else str(request.location)
            if location_name:
                try:
                    weather_data = await weather_service.get_current_weather(location_name)
                except WeatherServiceError as e:
                    logger.error(f"Weather service error: {e}")
                    raise HTTPException(status_code=400, detail=str(e))
        
        if not weather_data:
            raise HTTPException(status_code=400, detail="Weather data or location required")
        
        # Generate suggestion
        from app.services.llm_service import llm_service
        suggestion = await llm_service.generate_category_suggestion(
            request.category.value,
            weather_data.dict() if hasattr(weather_data, "dict") else weather_data,
            request.language
        )
        
        return {
            "suggestion": suggestion,
            "category": request.category.value,
            "weather_data": weather_data.dict() if hasattr(weather_data, "dict") else weather_data,
            "session_id": request.session_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in suggestion endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.ENVIRONMENT == "development"
    )

