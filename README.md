# 🌤️ AI Weather Chatbot

A modern, intelligent weather chatbot application built with React, FastAPI, and LangGraph. Features Japanese language support, voice input, and AI-powered travel suggestions based on weather conditions.

![Status](https://img.shields.io/badge/status-production-green)
![License](https://img.shields.io/badge/license-MIT-blue)

## ✨ Features

- 🤖 **AI-Powered Chat**: Natural language conversations about weather using OpenAI or Google Gemini
- 🌍 **Multi-Language Support**: Default Japanese interface with English support
- 🎤 **Voice Input**: Speech-to-text with automatic language detection (Japanese/English)
- 🌤️ **Real-Time Weather**: Current weather and forecasts from OpenWeatherMap API
- 🎯 **Smart Suggestions**: AI-generated recommendations for:
  - ✈️ Travel & Tourism
  - 👕 Fashion & Outfits
  - 🏋️ Sports & Activities
  - 🎵 Music & Entertainment
  - 🌾 Agriculture
- 📱 **Responsive Design**: Beautiful, modern UI built with Tailwind CSS
- ☁️ **Cloud Ready**: Deployed on Google Cloud Platform (Cloud Run)

## 🏗️ Architecture

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│   React     │  ──────▶│   FastAPI    │  ──────▶│  LangGraph  │
│  Frontend   │         │   Backend    │         │  Orchestrator│
└─────────────┘         └──────────────┘         └─────────────┘
                                                         │
                                                         ▼
                                                ┌──────────────┐
                                                │   OpenAI /    │
                                                │   Gemini API  │
                                                └──────────────┘
```

### Tech Stack

**Frontend:**
- React 18
- Tailwind CSS
- Framer Motion
- Web Speech API
- Axios

**Backend:**
- FastAPI (Python)
- LangGraph (AI Orchestration)
- OpenAI / Google Gemini
- OpenWeatherMap API
- MongoDB (optional)

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ (or 20+ for local development)
- Python 3.9+
- npm or yarn
- API Keys:
  - OpenAI API key OR Google Gemini API key
  - OpenWeatherMap API key

### Local Development

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd AITF-Assignment
   ```

2. **Install dependencies**
   ```bash
   # Install root dependencies
   npm install
   
   # Install frontend dependencies
   cd client
   npm install --legacy-peer-deps
   cd ..
   
   # Install backend dependencies
   cd backend-langgraph
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cd ..
   ```

3. **Configure environment variables**
   ```bash
   # Backend
   cp env.example .env
   # Edit .env and add your API keys
   
   # Frontend
   cd client
   cp .env.example .env
   # Edit .env and set REACT_APP_API_URL=http://localhost:8000/api
   cd ..
   ```

4. **Start the development servers**
   ```bash
   # Start both frontend and backend
   npm run dev
   
   # Or start separately:
   # Backend only
   npm run server
   
   # Frontend only (uses deployed backend)
   npm run client
   ```

5. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## 📦 Project Structure

```
AITF-Assignment/
├── client/                 # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── services/       # API service layer
│   │   └── contexts/       # React contexts
│   ├── public/            # Static assets
│   ├── Dockerfile         # Frontend Docker config
│   └── package.json
│
├── backend-langgraph/      # Python FastAPI backend
│   ├── app/
│   │   ├── graph/         # LangGraph workflow
│   │   ├── services/      # Business logic
│   │   ├── models.py      # Pydantic models
│   │   └── main.py        # FastAPI app
│   ├── requirements.txt
│   └── Dockerfile
│
├── env.example            # Environment variables template
├── .gitignore            # Git ignore rules
└── README.md            # This file
```

## ☁️ Cloud Deployment

### Google Cloud Platform (GCP)

The application is designed for deployment on Google Cloud Run. See detailed deployment instructions in:
- `QUICK_START.md` - Quick deployment guide
- `DEPLOYMENT_GUIDE.md` - Comprehensive deployment guide

**Quick Deploy:**
```powershell
.\quick-deploy.ps1 -ProjectId YOUR_PROJECT_ID
```

**Manual Deploy:**
```powershell
# Backend
cd backend-langgraph
gcloud run deploy ai-weather-backend --source . --region us-central1 \
  --allow-unauthenticated --port 8000 --project YOUR_PROJECT_ID

# Frontend
cd client
gcloud run deploy ai-weather-frontend --source . --region us-central1 \
  --allow-unauthenticated --port 80 --project YOUR_PROJECT_ID \
  --set-build-env-vars REACT_APP_API_URL="YOUR_BACKEND_URL/api"
```

## 🔧 Configuration

### Environment Variables

**Backend (.env):**
- `OPENAI_API_KEY` - Your OpenAI API key
- `GEMINI_API_KEY` - Your Google Gemini API key (optional)
- `OPENWEATHER_API_KEY` - Your OpenWeatherMap API key
- `MONGODB_URI` - MongoDB connection string (optional)
- `JWT_SECRET` - Secret key for JWT tokens
- `CORS_ORIGINS` - Allowed CORS origins

**Frontend (client/.env):**
- `REACT_APP_API_URL` - Backend API URL

### API Keys Setup

1. **OpenWeatherMap**: https://openweathermap.org/api
   - Free tier: 60 calls/minute, 1,000,000 calls/month

2. **OpenAI**: https://platform.openai.com/api-keys
   - Pay-as-you-go pricing

3. **Google Gemini**: https://makersuite.google.com/app/apikey
   - Free tier available

## 📝 Usage

### Chat Interface

1. Start a conversation by asking about weather:
   - "What's the weather in Tokyo?"
   - "東京の天気は？"
   - "What is the wind speed?"

2. Use voice input by clicking the microphone button
   - Supports both Japanese and English
   - Automatically detects language

3. Get category-specific suggestions:
   - Click category buttons (Travel, Fashion, Sports, etc.)
   - Get AI-powered recommendations based on current weather

### Example Queries

- Weather information: "What's the temperature in Osaka?"
- Forecast: "Will it rain tomorrow in Kyoto?"
- Suggestions: Click "Travel" button for travel recommendations
- Multi-language: Ask in Japanese or English

## 🧪 Development

### Running Tests

```bash
# Frontend tests
cd client
npm test

# Backend tests (if available)
cd backend-langgraph
pytest
```

### Building for Production

```bash
# Frontend
cd client
npm run build

# Backend (Docker)
cd backend-langgraph
docker build -t ai-weather-backend .
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- OpenWeatherMap for weather data API
- OpenAI / Google for AI capabilities
- React and FastAPI communities
- LangGraph for workflow orchestration

## 📞 Support

For issues and questions:
- Check `DEPLOYMENT_GUIDE.md` for deployment help
- Review `QUICK_START.md` for quick setup
- Open an issue on GitHub

---

**Built with ❤️ using React, FastAPI, and LangGraph**

# ai_weather_chatbot_
