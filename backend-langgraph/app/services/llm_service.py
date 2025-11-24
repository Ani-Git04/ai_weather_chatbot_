"""LLM service for query understanding and response generation."""
import os
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
import json
import logging

logger = logging.getLogger(__name__)


class LLMService:
    """Service for LLM interactions."""
    
    def __init__(self):
        """Initialize LLM service."""
        self.llm = None
        self._initialize_llm()
    
    def _initialize_llm(self):
        """Initialize the LLM based on available API keys."""
        if settings.OPENAI_API_KEY:
            try:
                self.llm = ChatOpenAI(
                    model=settings.LLM_MODEL,
                    temperature=settings.LLM_TEMPERATURE,
                    max_tokens=settings.LLM_MAX_TOKENS,
                    api_key=settings.OPENAI_API_KEY
                )
                logger.info(f"Initialized OpenAI LLM with model {settings.LLM_MODEL}")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI LLM: {e}")
        
        if not self.llm and settings.GEMINI_API_KEY:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-pro",
                    temperature=settings.LLM_TEMPERATURE,
                    google_api_key=settings.GEMINI_API_KEY
                )
                logger.info("Initialized Google Gemini LLM")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini LLM: {e}")
        
        if not self.llm:
            logger.warning("No LLM available - using fallback responses")
    
    async def understand_query(self, message: str, language: str = "ja") -> Dict[str, Any]:
        """
        Understand user query and extract intent, location, and time reference.
        
        Args:
            message: User's message
            language: Language code (en/ja)
            
        Returns:
            Dictionary with extracted information
        """
        if not self.llm:
            return self._fallback_understanding(message, language)
        
        system_prompt = """You are an expert at understanding user queries about weather and travel.
Extract the following information from the user's message:
1. Location (city name, country, or region) - ALWAYS try to extract if mentioned, even in general questions
2. Intent (weather_query, forecast_query, general_chat, suggestion_request, historical_query)
3. Time reference (current, today, tomorrow, future, past, or specific date like "15 November")
4. Whether it's asking about current weather, forecast, or historical weather

IMPORTANT: If ANY location is mentioned (city, country, region), extract it. Even if the question seems general, 
if a place is mentioned, extract it so weather data can be fetched for context.

Return ONLY valid JSON in this format (use double curly braces to escape):
{{
    "location": "city name or null (extract ANY location mentioned)",
    "intent": "weather_query|forecast_query|general_chat|suggestion_request|historical_query",
    "time_reference": "current|today|tomorrow|future|past|specific_date|null",
    "is_weather_query": true/false,
    "is_forecast_query": true/false,
    "is_historical_query": true/false
}}"""
        
        user_prompt = f"User message: {message}\n\nExtract the information and return JSON only."
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("human", user_prompt)
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({})
            
            # Parse JSON from response
            content = response.content.strip()
            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            result = json.loads(content)
            return result
            
        except Exception as e:
            logger.error(f"Error understanding query: {e}")
            return self._fallback_understanding(message, language)
    
    def _fallback_understanding(self, message: str, language: str) -> Dict[str, Any]:
        """Fallback understanding when LLM is not available."""
        message_lower = message.lower()
        
        # Simple location extraction
        location = None
        common_cities = ["osaka", "tokyo", "kyoto", "london", "paris", "new york", "jabalpur"]
        for city in common_cities:
            if city in message_lower:
                location = city
                break
        
        # Simple intent detection - expanded keywords
        weather_keywords = ["weather", "temperature", "temp", "rain", "wind", "humidity", "wind speed", 
                           "feels like", "sunny", "cloudy", "precipitation", "pressure", "visibility"]
        is_weather = any(word in message_lower for word in weather_keywords)
        
        # Forecast keywords - including "predict", "next day", dates, etc.
        forecast_keywords = ["forecast", "tomorrow", "future", "next week", "next days", "next day", 
                            "predict", "prediction", "will it", "upcoming", "coming days", "later"]
        
        # Historical keywords
        historical_keywords = ["yesterday", "last week", "last month", "past", "was it", "did it", 
                             "historical", "previous", "ago"]
        is_historical = any(word in message_lower for word in historical_keywords)
        
        # Check for date patterns (e.g., "15 november", "november 15", "15th", etc.)
        import re
        has_date = bool(re.search(r'\b\d{1,2}\s*(november|december|january|february|march|april|may|june|july|august|september|october|nov|dec|jan|feb|mar|apr|may|jun|jul|aug|sep|oct)\b', message_lower))
        has_date_pattern = bool(re.search(r'\b(november|december|january|february|march|april|may|june|july|august|september|october)\s+\d{1,2}\b', message_lower))
        
        # Determine if date is future or past
        is_future_date = False
        is_past_date = False
        if has_date or has_date_pattern:
            # Simple check: if date is mentioned and it's not in historical keywords, assume future
            if not is_historical:
                is_future_date = True
        
        is_forecast = any(word in message_lower for word in forecast_keywords) or is_future_date
        
        # Determine time reference
        time_ref = None
        if is_historical or is_past_date:
            time_ref = "past"
        elif is_forecast or is_future_date:
            time_ref = "future"
        elif is_weather:
            time_ref = "current"
        
        # Determine intent
        if is_historical:
            intent = "historical_query"
        elif is_forecast:
            intent = "forecast_query"
        elif is_weather:
            intent = "weather_query"
        else:
            intent = "general_chat"
        
        return {
            "location": location,
            "intent": intent,
            "time_reference": time_ref,
            "is_weather_query": is_weather or is_forecast or is_historical,
            "is_forecast_query": is_forecast,
            "is_historical_query": is_historical
        }
    
    async def generate_response(
        self,
        message: str,
        weather_data: Optional[Dict[str, Any]] = None,
        forecast_data: Optional[Dict[str, Any]] = None,
        language: str = "ja",
        time_reference: Optional[str] = None,
        is_forecast_query: bool = False,
        is_historical_query: bool = False,
        specific_date: Optional[str] = None,
        location: Optional[str] = None
    ) -> str:
        """
        Generate a natural language response.
        
        Args:
            message: User's original message
            weather_data: Current weather data
            forecast_data: Forecast data
            language: Response language
            time_reference: Time reference (current, tomorrow, future, past, etc.)
            is_forecast_query: Whether this is a forecast query
            is_historical_query: Whether this is a historical query
            specific_date: Specific date mentioned in query
            location: Location mentioned in query
            
        Returns:
            Generated response
        """
        if not self.llm:
            return self._fallback_response(message, weather_data, language)
        
        system_prompt_en = """You are a helpful weather and travel assistant. 
Provide clear, accurate, and friendly responses about weather conditions.

IMPORTANT RULES:
1. Answer the user's specific question directly using the provided weather data
2. If the user asks about FUTURE dates, NEXT DAY, TOMORROW, or specific future dates, you MUST use the FORECAST data
3. If forecast data is provided, use it to answer questions about future weather
4. For current weather questions, use the current weather data
5. For historical/past date questions, explain that historical data is not available in the free tier
6. ALWAYS use the weather data provided - it's automatically fetched for the location mentioned
7. Be concise but informative
8. Include specific numbers (temperature, wind speed, humidity, etc.) when available
9. If asking about umbrella/rain, check precipitation probability and give clear yes/no advice
10. When answering about future dates, mention the specific date or "tomorrow"/"next day" in your response
11. If weather data is available for a location, use it to provide context even for general questions"""
        
        system_prompt_ja = """あなたは親切な天気と旅行のアシスタントです。
天気条件について明確で正確で親しみやすい回答を提供してください。
- ユーザーの具体的な質問に直接答える
- 提供された天気データを使用して正確な情報を提供する
- 簡潔だが情報量が多い
- 天気データが利用可能な場合、具体的な数値（気温、風速、湿度など）を含める
- 傘/雨について尋ねられた場合、降水確率を確認し、明確なはい/いいえのアドバイスを提供する"""
        
        system_prompt = system_prompt_en if language == "en" else system_prompt_ja
        
        weather_context = ""
        if weather_data:
            weather_context = f"""
Current Weather Data:
- Location: {weather_data.get('location', 'Unknown')}
- Temperature: {weather_data.get('temperature', 'N/A')}°C
- Condition: {weather_data.get('description', 'Unknown')}
- Wind Speed: {weather_data.get('wind_speed', 'N/A')} m/s
- Humidity: {weather_data.get('humidity', 'N/A')}%
- Visibility: {weather_data.get('visibility', 'N/A')} km
"""
        
        if forecast_data:
            weather_context += f"""
Forecast Data (for future dates):
{json.dumps(forecast_data, indent=2)}

IMPORTANT: If the user asks about future dates, tomorrow, next day, or specific dates, you MUST use this forecast data, NOT the current weather data above."""
        
        # Add context about the query type
        query_context = ""
        if is_historical_query or (time_reference == "past"):
            query_context = "\n\nIMPORTANT: The user is asking about HISTORICAL/PAST weather. Historical weather data is not available in the free tier. Politely explain this limitation."
        elif is_forecast_query or (time_reference and time_reference in ["tomorrow", "future", "specific_date"]):
            query_context = f"\n\nIMPORTANT: The user is asking about FUTURE weather{f' for {specific_date}' if specific_date else ''}. You MUST use the forecast data provided above, not the current weather data."
        elif time_reference == "current":
            query_context = "\n\nThe user is asking about CURRENT weather. Use the current weather data."
        elif location and weather_data:
            query_context = f"\n\nNote: Weather data has been automatically fetched for {location}. Use this data to provide context and answer the user's question, even if it's not explicitly about weather."
        
        user_prompt = f"User question: {message}\n\n{weather_context}{query_context}\n\nProvide a helpful response that directly answers the user's question."
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("human", user_prompt)
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({})
            return response.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return self._fallback_response(message, weather_data, language)
    
    def _fallback_response(self, message: str, weather_data: Optional[Dict[str, Any]], language: str) -> str:
        """Fallback response when LLM is not available."""
        if language == "ja":
            if weather_data:
                return f"{weather_data.get('location', 'その場所')}の現在の気温は{weather_data.get('temperature', 'N/A')}°Cです。{weather_data.get('description', '')}"
            return "申し訳ございませんが、天気情報を取得できませんでした。"
        else:
            if weather_data:
                return f"The current temperature in {weather_data.get('location', 'that location')} is {weather_data.get('temperature', 'N/A')}°C, {weather_data.get('description', '')}"
            return "Sorry, I couldn't retrieve weather information."
    
    async def generate_category_suggestion(
        self,
        category: str,
        weather_data: Dict[str, Any],
        language: str = "en"
    ) -> str:
        """
        Generate category-based suggestion.
        
        Args:
            category: Category (travel, fashion, sport, music, farming, general)
            weather_data: Weather data
            language: Response language
            
        Returns:
            Category-specific suggestion
        """
        if not self.llm:
            return self._fallback_suggestion(category, weather_data, language)
        
        category_prompts = {
            "travel": {
                "en": "You are a travel advisor. Based on the weather, suggest the best sightseeing spots, activities, and places to visit. Include what to wear and what to bring.",
                "ja": "あなたは旅行アドバイザーです。天気に基づいて、最高の観光スポット、アクティビティ、訪問場所を提案してください。着るものと持参するものを含めてください。"
            },
            "fashion": {
                "en": "You are a fashion advisor. Based on the temperature and weather conditions, suggest the most suitable outfit and clothing coordination.",
                "ja": "あなたはファッションアドバイザーです。気温と天気条件に基づいて、最も適した服装とコーディネートを提案してください。"
            },
            "sport": {
                "en": "You are a sports advisor. Suggest safe and enjoyable exercises and activities suitable for the current weather conditions.",
                "ja": "あなたはスポーツアドバイザーです。現在の天気条件に適した安全で楽しい運動やアクティビティを提案してください。"
            },
            "music": {
                "en": "You are a music advisor. Suggest musical activities, songs, or entertainment that match the weather and mood.",
                "ja": "あなたは音楽アドバイザーです。天気や気分に合う音楽活動、曲、またはエンターテイメントを提案してください。"
            },
            "farming": {
                "en": "You are an agriculture advisor. Suggest farming or gardening tasks based on the weather conditions.",
                "ja": "あなたは農業アドバイザーです。天気条件に基づいて農業や園芸作業を提案してください。"
            },
            "general": {
                "en": "You are a lifestyle advisor. Provide practical daily life advice based on the weather conditions.",
                "ja": "あなたはライフスタイルアドバイザーです。天気条件に基づいて実用的な日常生活のアドバイスを提供してください。"
            }
        }
        
        system_prompt = category_prompts.get(category, category_prompts["general"]).get(language, category_prompts["general"]["en"])
        
        weather_context = f"""
Weather Information:
- Location: {weather_data.get('location', 'Unknown')}
- Temperature: {weather_data.get('temperature', 'N/A')}°C
- Condition: {weather_data.get('description', 'Unknown')}
- Wind Speed: {weather_data.get('wind_speed', 'N/A')} m/s
- Humidity: {weather_data.get('humidity', 'N/A')}%
"""
        
        user_prompt = f"Based on this weather information, provide a practical {category} suggestion (under 150 words):\n\n{weather_context}"
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("human", user_prompt)
            ])
            
            chain = prompt | self.llm
            response = await chain.ainvoke({})
            return response.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating category suggestion: {e}")
            return self._fallback_suggestion(category, weather_data, language)
    
    def _fallback_suggestion(self, category: str, weather_data: Dict[str, Any], language: str) -> str:
        """Fallback suggestion when LLM is not available."""
        temp = weather_data.get('temperature', 20)
        condition = weather_data.get('description', 'clear')
        
        if language == "ja":
            suggestions = {
                "travel": f"気温{temp}°C、{condition}の天気です。観光に最適な日です。",
                "fashion": f"{temp}°Cの気温に合わせた服装をお勧めします。",
                "sport": f"この天気条件で運動するのに適しています。",
                "music": f"この天気に合う音楽をお楽しみください。",
                "farming": f"この天気条件で農作業を行うことができます。",
                "general": f"天気は{condition}で、気温は{temp}°Cです。"
            }
        else:
            suggestions = {
                "travel": f"With {temp}°C and {condition} weather, it's perfect for sightseeing.",
                "fashion": f"Recommended clothing for {temp}°C temperature.",
                "sport": f"Suitable weather conditions for exercise.",
                "music": f"Enjoy music that matches this weather.",
                "farming": f"Farming tasks can be done in these weather conditions.",
                "general": f"Weather is {condition} with {temp}°C temperature."
            }
        
        return suggestions.get(category, suggestions["general"])


llm_service = LLMService()

