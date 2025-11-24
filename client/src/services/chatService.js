import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

class ChatService {
  constructor() {
    this.api = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Add response interceptor for error handling
    this.api.interceptors.response.use(
      (response) => response,
      (error) => {
        console.error('API Error:', error);
        if (error.response?.data?.error) {
          throw new Error(error.response.data.error);
        }
        throw new Error('ネットワークエラーが発生しました');
      }
    );
  }

  async createSession(data) {
    try {
      const response = await this.api.post('/chat/session', data);
      return response.data;
    } catch (error) {
      console.error('Create session error:', error);
      throw error;
    }
  }

  async sendMessage(data) {
    try {
      // Use new LangGraph backend endpoint
      const response = await this.api.post('/chat', {
        message: data.message,
        session_id: data.sessionId,
        language: data.language || 'ja',
        category: data.category || null,
        location: data.location || null
      });
      return {
        success: true,
        data: {
          userMessage: {
            type: 'user',
            content: data.message,
            timestamp: new Date()
          },
          assistantMessage: {
            type: 'assistant',
            content: response.data.message,
            timestamp: response.data.timestamp || new Date()
          },
          weatherData: response.data.weather_data ? {
            location: {
              name: response.data.weather_data.location,
              country: response.data.weather_data.country
            },
            current: {
              temperature: response.data.weather_data.temperature,
              description: response.data.weather_data.description,
              humidity: response.data.weather_data.humidity,
              windSpeed: response.data.weather_data.wind_speed,
              visibility: response.data.weather_data.visibility ? response.data.weather_data.visibility * 1000 : null,
              feelsLike: response.data.weather_data.feels_like,
              sunrise: response.data.weather_data.sunrise,
              sunset: response.data.weather_data.sunset
            }
          } : null,
          suggestions: response.data.suggestion ? [response.data.suggestion] : null
        }
      };
    } catch (error) {
      console.error('Send message error:', error);
      throw error;
    }
  }

  async getChatHistory(sessionId, limit = 50, offset = 0) {
    try {
      const response = await this.api.get(`/chat/history/${sessionId}`, {
        params: { limit, offset }
      });
      return response.data;
    } catch (error) {
      console.error('Get chat history error:', error);
      throw error;
    }
  }

  async updatePreferences(sessionId, preferences) {
    try {
      const response = await this.api.put(`/chat/preferences/${sessionId}`, {
        preferences
      });
      return response.data;
    } catch (error) {
      console.error('Update preferences error:', error);
      throw error;
    }
  }

  async getUserSessions(userId, limit = 10, offset = 0) {
    try {
      const response = await this.api.get(`/chat/sessions/${userId}`, {
        params: { limit, offset }
      });
      return response.data;
    } catch (error) {
      console.error('Get user sessions error:', error);
      throw error;
    }
  }
}

export const chatService = new ChatService();

