import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Plane, Shirt, Dumbbell, Music, Pencil, MessageCircle, 
  CloudSun, MapPin, Wind, Eye, Clock, Sunrise, Cloud, Sun, 
  Send, Mic, LogOut, User
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { chatService } from '../services/chatService';
import { weatherService } from '../services/weatherService';
import LoadingSpinner from './LoadingSpinner';
import UserProfile from './UserProfile';
import VoiceInput from './VoiceInput';

const Dashboard = () => {
  const { user, logout } = useAuth();
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [weatherData, setWeatherData] = useState(null);
  const [suggestions, setSuggestions] = useState(null);
  const [preferences, setPreferences] = useState({
    theme: user?.preferences?.theme || 'travel',
    language: user?.preferences?.language || 'ja',
    location: user?.preferences?.location || {
      city: 'Tokyo',
      country: 'JP'
    }
  });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isInitialized, setIsInitialized] = useState(false);
  const [showProfile, setShowProfile] = useState(false);
  const [activeTab, setActiveTab] = useState('Hourly');
  const [inputValue, setInputValue] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [stopVoiceRecording, setStopVoiceRecording] = useState(false);
  const [lastWeatherUpdate, setLastWeatherUpdate] = useState(null);
  const inputRef = useRef(null);

  const categories = [
    { 
      icon: Plane, 
      title: '旅行', 
      subtitle: '観光と外出の提案', 
      color: 'bg-gradient-to-br from-blue-400 to-blue-500', 
      textColor: 'text-white', 
      iconColor: 'text-white',
      value: 'travel'
    },
    { 
      icon: Shirt, 
      title: 'ファッション', 
      subtitle: '服装とコーディネート', 
      color: 'bg-gradient-to-br from-pink-400 to-rose-500', 
      textColor: 'text-white', 
      iconColor: 'text-white',
      value: 'fashion'
    },
    { 
      icon: Dumbbell, 
      title: 'スポーツ', 
      subtitle: '運動とアクティビティ', 
      color: 'bg-gradient-to-br from-emerald-400 to-green-500', 
      textColor: 'text-white', 
      iconColor: 'text-white',
      value: 'sports'
    },
    { 
      icon: Music, 
      title: '音楽', 
      subtitle: '音楽とエンターテイメント', 
      color: 'bg-gradient-to-br from-purple-400 to-violet-500', 
      textColor: 'text-white', 
      iconColor: 'text-white',
      value: 'music'
    },
    { 
      icon: Pencil, 
      title: '農業', 
      subtitle: '収穫と農薬', 
      color: 'bg-gradient-to-br from-amber-400 to-orange-500', 
      textColor: 'text-white', 
      iconColor: 'text-white',
      value: 'agriculture'
    },
    { 
      icon: MessageCircle, 
      title: '一般', 
      subtitle: '日常生活全般', 
      color: 'bg-gradient-to-br from-slate-400 to-gray-500', 
      textColor: 'text-white', 
      iconColor: 'text-white',
      value: 'general'
    }
  ];

  const quickSuggestions = [
    "風速はどれくらいですか？",
    "雨は降りますか？",
    "傘を持っていくべきですか？"
  ];

  // Weather actions - computed based on current weather data
  const getWeatherActions = () => [
    { icon: Cloud, label: '時間ごと' },
    { icon: Wind, label: '風速' },
    { icon: Sun, label: weatherData?.current?.humidity ?? weatherData?.humidity ? `${weatherData?.current?.humidity ?? weatherData?.humidity}%` : '57%' },
    { icon: Wind, label: 'スポット検索' },
    { icon: Eye, label: '視程' },
    { icon: Clock, label: weatherData?.current?.visibility ?? weatherData?.visibility ? `${Math.round((weatherData?.current?.visibility ?? weatherData?.visibility) / 1000)} km` : '10 km' },
    { icon: Sunrise, label: '日の出' },
    { icon: Cloud, label: weatherData?.current?.sunrise ?? weatherData?.sunrise ? formatTime(weatherData?.current?.sunrise ?? weatherData?.sunrise) : '06:20' },
    { icon: Sun, label: weatherData?.current?.sunset ?? weatherData?.sunset ? formatTime(weatherData?.current?.sunset ?? weatherData?.sunset) : '17:24' }
  ];

  // Initialize chat session and load initial weather data
  useEffect(() => {
    initializeSession();
  }, []);

  // Backup: Load initial weather data if somehow not loaded during initialization
  useEffect(() => {
    if (isInitialized && !weatherData && !isLoading) {
      // Load Tokyo weather data on startup if not already loaded
      loadWeatherData();
    }
  }, [isInitialized, weatherData, isLoading]);

  // Load weather data when location changes manually (not from chat responses)
  // This is handled separately in handleLocationChange to avoid conflicts

  // Sync with user preferences
  useEffect(() => {
    if (user?.preferences) {
      setPreferences(prev => ({
        ...prev,
        ...user.preferences
      }));
    }
  }, [user]);

  const initializeSession = async () => {
    try {
      setIsLoading(true);
      const response = await chatService.createSession({
        userId: user?._id || 'anonymous',
        preferences
      });
      setSessionId(response.data.sessionId);
      
      // Add welcome message
      setMessages([{
        type: 'bot',
        text: "こんにちは！AI天気アシスタントです。何かお手伝いできることはありますか？"
      }]);
      
      setIsInitialized(true);
      
      // Load initial Tokyo weather data after session is initialized
      if (!weatherData) {
        await loadWeatherData();
      }
    } catch (error) {
      console.error('Failed to initialize session:', error);
      setError('セッションの初期化に失敗しました');
    } finally {
      setIsLoading(false);
    }
  };

  const loadWeatherData = async () => {
    try {
      const city = preferences.location?.city || 'Tokyo';
      const country = preferences.location?.country || 'JP';
      
      const weather = await weatherService.getCurrentWeather(city, country);
      if (weather.data) {
        setWeatherData(weather.data);
        setLastWeatherUpdate(Date.now());
      }
    } catch (error) {
      console.error('Failed to load weather data:', error);
    }
  };

  const handleSendMessage = async (message, isVoiceInput = false) => {
    if (!sessionId || !message.trim()) return;

    try {
      setIsLoading(true);
      setError(null);

      // Add user message immediately
      const userMessage = {
        type: 'user',
        text: message,
        content: message,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, userMessage]);

      // Send message to backend (new LangGraph backend)
      const response = await chatService.sendMessage({
        sessionId,
        message,
        isVoiceInput,
        language: preferences.language || 'ja',
        location: preferences.location,
        category: null // Will be set when user clicks category
      });

      // Add assistant response
      const assistantMessage = {
        type: 'bot',
        text: response.data.assistantMessage.content,
        content: response.data.assistantMessage.content,
        timestamp: new Date(response.data.assistantMessage.timestamp)
      };
      setMessages(prev => [...prev, assistantMessage]);

      // Update weather data and suggestions if available
      if (response.data.weatherData) {
        // Always update weather data from chat responses (most recent)
        setWeatherData(response.data.weatherData);
        setLastWeatherUpdate(Date.now()); // Mark as fresh data
        
        // Extract and update location from weather data if available
        const weatherLocation = response.data.weatherData.location;
        
        if (weatherLocation) {
          // Handle both string and object formats
          let city, country;
          if (typeof weatherLocation === 'string') {
            city = weatherLocation;
            country = response.data.weatherData.location?.country || response.data.weatherData.country || preferences.location?.country || 'JP';
          } else if (weatherLocation && typeof weatherLocation === 'object') {
            // Location is an object with name and country properties
            city = weatherLocation.name || weatherLocation.city || String(weatherLocation);
            country = weatherLocation.country || response.data.weatherData.country || preferences.location?.country || 'JP';
          } else {
            // Fallback: use location as string
            city = String(weatherLocation);
            country = response.data.weatherData.location?.country || response.data.weatherData.country || preferences.location?.country || 'JP';
          }
          
          // Only update if location actually changed
          if (city && (city !== preferences.location?.city || country !== preferences.location?.country)) {
            // Update preferences with the new location
            const newLocation = { city, country };
            setPreferences(prev => ({ ...prev, location: newLocation }));
            
            // Update session preferences
            if (sessionId) {
              await chatService.updatePreferences(sessionId, { ...preferences, location: newLocation });
            }
          }
        }
      }
      if (response.data.suggestions && response.data.suggestions.length > 0) {
        setSuggestions(response.data.suggestions);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      setError('メッセージの送信に失敗しました');
    } finally {
      setIsLoading(false);
    }
  };

  const handleThemeChange = async (theme) => {
    setPreferences(prev => ({ ...prev, theme }));
    if (sessionId) {
      await chatService.updatePreferences(sessionId, { ...preferences, theme });
    }
    
    // Automatically generate category suggestion when category is clicked
    // Use the current location from preferences (which should be updated from last message)
    if (sessionId) {
      try {
        setIsLoading(true);
        const categoryMap = {
          'travel': 'travel',
          'fashion': 'fashion',
          'sports': 'sport',
          'music': 'music',
          'agriculture': 'farming',
          'general': 'general'
        };
        
        const category = categoryMap[theme] || 'general';
        
        // Use current preferences.location which should have the last mentioned location
        const currentLocation = preferences.location || { city: 'Tokyo', country: 'JP' };
        
        // Call suggestion endpoint
        const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';
        const response = await fetch(`${API_BASE_URL}/suggestions`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            category: category,
            location: currentLocation,
            language: preferences.language || 'ja',
            session_id: sessionId
          })
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.suggestion) {
            // Add suggestion as bot message
            const suggestionMessage = {
              type: 'bot',
              text: data.suggestion,
              content: data.suggestion,
              timestamp: new Date()
            };
            setMessages(prev => [...prev, suggestionMessage]);
            setSuggestions([data.suggestion]);
          }
        }
      } catch (error) {
        console.error('Failed to get category suggestion:', error);
      } finally {
        setIsLoading(false);
      }
    }
  };

  const handleLocationChange = async (location) => {
    setPreferences(prev => ({ ...prev, location }));
    if (sessionId) {
      await chatService.updatePreferences(sessionId, { ...preferences, location });
    }
    // Load fresh weather data for the new location
    try {
      const city = location?.city || 'Tokyo';
      const country = location?.country || 'JP';
      const weather = await weatherService.getCurrentWeather(city, country);
      if (weather.data) {
        setWeatherData(weather.data);
        setLastWeatherUpdate(Date.now());
      }
    } catch (error) {
      console.error('Failed to load weather data:', error);
    }
  };

  const handleUseMyLocation = async () => {
    try {
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(async (position) => {
          const { latitude, longitude } = position.coords;
          // Get weather by coordinates
          const weather = await weatherService.getCurrentWeatherByCoordinates(latitude, longitude);
          if (weather.data) {
            handleLocationChange({
              city: weather.data.location?.name || '現在地',
              country: weather.data.location?.country || '',
              coordinates: { lat: latitude, lon: longitude }
            });
          }
        });
      }
    } catch (error) {
      console.error('Failed to get location:', error);
      setError('位置情報の取得に失敗しました');
    }
  };

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (inputValue.trim() && !isLoading) {
      handleSendMessage(inputValue.trim(), false);
      setInputValue('');
    }
  };

  const handleVoiceInput = (text, isVoice) => {
    if (isVoice && text) {
      // Voice input - send the message
      handleSendMessage(text, isVoice);
      setInputValue(''); // Clear input after sending
      setStopVoiceRecording(true); // Trigger stop
      setTimeout(() => setStopVoiceRecording(false), 100); // Reset trigger
    } else {
      handleSendMessage(text, isVoice);
    }
  };

  const handleVoiceTranscription = (text) => {
    // Update input field with live transcription
    if (text) {
      setInputValue(text);
    }
  };

  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    return new Date(timestamp).toLocaleTimeString('ja-JP', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getWeatherIcon = () => {
    if (!weatherData) return CloudSun;
    const condition = weatherData.description?.toLowerCase() || '';
    if (condition.includes('sun') || condition.includes('clear')) return Sun;
    if (condition.includes('cloud')) return Cloud;
    return CloudSun;
  };

  const WeatherIcon = getWeatherIcon();

  if (!isInitialized && isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-purple-50">
        <div className="text-center">
          <LoadingSpinner size="large" />
          <p className="text-gray-700 mt-4 font-noto">初期化中...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50 p-4 lg:p-6">
      <div className="max-w-7xl mx-auto w-full">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            <CloudSun className="w-10 h-10 text-blue-500" />
            <h1 className="text-3xl font-bold text-gray-800">AI天気チャット</h1>
          </div>
          <div className="flex items-center gap-3">
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setShowProfile(true)}
              className="w-10 h-10 rounded-full bg-orange-100 flex items-center justify-center hover:bg-orange-200 transition-colors"
            >
              <div className="w-6 h-6 rounded-full bg-orange-300"></div>
            </motion.button>
          </div>
        </div>

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start w-full">
          {/* Left Section - Categories */}
          <div className="space-y-4 flex flex-col w-full">
            <h2 className="text-xl font-semibold text-gray-700 mb-4">カテゴリー</h2>
            <div className="grid grid-cols-2 gap-4">
              {categories.map((cat, idx) => (
                <div
                  key={idx}
                  onClick={() => handleThemeChange(cat.value)}
                  className={`${cat.color} rounded-3xl p-6 flex flex-col items-center justify-center text-center relative overflow-hidden transition-all hover:scale-105 hover:shadow-xl cursor-pointer shadow-md h-28 ${
                    preferences.theme === cat.value ? 'ring-4 ring-blue-300' : ''
                  }`}
                >
                  <cat.icon className={`w-8 h-8 ${cat.iconColor} mb-2 drop-shadow-sm`} />
                  <h3 className={`font-bold ${cat.textColor} text-lg drop-shadow-sm`}>
                    {cat.title}
                  </h3>
                  <p className={`text-xs ${cat.textColor} opacity-90 mt-1`}>
                    {cat.subtitle}
                  </p>
                </div>
              ))}
            </div>

            {/* Weather Info Card */}
            <div className="bg-white rounded-3xl p-6 shadow-lg border-2 border-blue-200 mt-6 flex-shrink-0">
              <div className="flex items-center gap-2 text-sm text-gray-500 mb-4">
                <MapPin className="w-4 h-4" />
                <span>{weatherData?.location?.name || preferences.location?.city || 'Jabalpur'}</span>
                {isLoading && <span className="text-blue-500">読み込み中...</span>}
              </div>
              
              <div className="flex items-center justify-between mb-6">
                <div>
                  <div className="text-5xl font-bold text-gray-800">
                    {weatherData?.current?.temperature ?? weatherData?.temperature ?? '15'}°C
                  </div>
                  <div className="text-gray-600 mt-2">
                    {weatherData?.current?.description ?? weatherData?.description ?? 'Mostly Clear'}
                  </div>
                </div>
                <WeatherIcon className="w-24 h-24 text-yellow-400" />
              </div>

              <button 
                onClick={handleUseMyLocation}
                className="w-full bg-green-50 text-green-600 py-2 px-4 rounded-full text-sm font-medium mb-3 border border-green-200"
              >
                📍 現在地を使用
              </button>

              <div className="flex gap-2">
                <button 
                  onClick={() => {
                    const city = prompt('都市名を入力してください:');
                    if (city) {
                      handleLocationChange({ city, country: preferences.location?.country || '' });
                    }
                  }}
                  className="flex-1 bg-blue-500 text-white py-2 px-4 rounded-full text-sm font-medium flex items-center justify-center gap-2"
                >
                  <MapPin className="w-4 h-4" />
                  都市を変更
                </button>
                <button className="flex-1 bg-green-500 text-white py-2 px-4 rounded-full text-sm font-medium flex items-center justify-center gap-2">
                  いいね ⭐ 8
                </button>
              </div>

              {/* Weather Actions Grid */}
              <div className="grid grid-cols-3 gap-3 mt-6">
                {getWeatherActions().map((action, idx) => (
                  <button
                    key={idx}
                    onClick={() => idx === 0 && setActiveTab('Hourly')}
                    className={`${
                      activeTab === action.label ? 'bg-blue-100 border-blue-300' : 'bg-gray-50 border-gray-200'
                    } border-2 rounded-2xl p-3 flex flex-col items-center justify-center transition-all hover:scale-105`}
                  >
                    <action.icon className={`w-5 h-5 mb-1 ${
                      activeTab === action.label ? 'text-blue-500' : 'text-gray-400'
                    }`} />
                    <span className="text-xs text-gray-600 font-medium">{action.label}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Right Section - Chat */}
          <div className="bg-white rounded-3xl shadow-lg p-6 flex flex-col h-[700px] w-full lg:sticky lg:top-6">
            <h2 className="text-xl font-semibold text-gray-700 mb-4">天気チャット</h2>
            
            {/* Chat Messages */}
            <div className="flex-1 overflow-y-auto space-y-4 mb-4">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {msg.type === 'bot' && (
                    <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center mr-2 flex-shrink-0">
                      <CloudSun className="w-5 h-5 text-white" />
                    </div>
                  )}
                  <div
                    className={`max-w-md p-4 rounded-2xl ${
                      msg.type === 'user'
                        ? 'bg-blue-500 text-white'
                        : 'bg-gray-100 text-gray-800'
                    }`}
                  >
                    {msg.text || msg.content}
                  </div>
                </div>
              ))}
              
              {isLoading && (
                <div className="flex justify-start">
                  <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center mr-2 flex-shrink-0">
                    <CloudSun className="w-5 h-5 text-white" />
                  </div>
                  <div className="bg-gray-100 text-gray-800 p-4 rounded-2xl">
                    <div className="flex items-center space-x-2">
                      <LoadingSpinner size="small" />
                      <span className="text-sm">考えています...</span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Suggestions */}
            <div className="flex gap-2 mb-4 flex-wrap">
              {(suggestions && suggestions.length > 0 ? suggestions : quickSuggestions).map((suggestion, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    setInputValue(suggestion);
                    inputRef.current?.focus();
                  }}
                  className="text-xs bg-gray-100 text-gray-600 px-4 py-2 rounded-full hover:bg-gray-200 transition-colors"
                >
                  {suggestion}
                </button>
              ))}
            </div>

            {/* Input Area */}
            <div className="flex gap-2 items-center">
              <VoiceInput
                onVoiceInput={handleVoiceInput}
                isEnabled={true}
                language="auto"
                compact={true}
                onListeningChange={setIsListening}
                onTranscriptionUpdate={handleVoiceTranscription}
                manualSubmit={true}
                externalStop={stopVoiceRecording}
              />
              
              <input
                ref={inputRef}
                type="text"
                value={inputValue}
                onChange={(e) => {
                  if (!isListening) {
                    setInputValue(e.target.value);
                  }
                }}
                onKeyPress={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    if (isListening) {
                      handleVoiceInput(inputValue, true);
                    } else {
                      handleSubmit(e);
                    }
                  }
                }}
                placeholder="天気予報について聞いてください..."
                disabled={isLoading}
                className="flex-1 border-2 border-gray-200 rounded-full px-5 py-3 text-sm focus:outline-none focus:border-blue-400 disabled:opacity-50"
              />
              
              <button
                onClick={() => {
                  if (isListening) {
                    if (inputValue.trim()) {
                      setStopVoiceRecording(true);
                      setTimeout(() => {
                        handleVoiceInput(inputValue.trim(), true);
                        setStopVoiceRecording(false);
                      }, 100);
                    } else {
                      setStopVoiceRecording(true);
                      setTimeout(() => setStopVoiceRecording(false), 100);
                    }
                  } else {
                    handleSubmit();
                  }
                }}
                disabled={(!inputValue.trim() && !isListening) || isLoading}
                className={`w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0 transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  isListening 
                    ? 'bg-orange-500 hover:bg-orange-600' 
                    : 'bg-blue-500 hover:bg-blue-600'
                }`}
              >
                <Send className="w-5 h-5 text-white" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* User Profile Modal */}
      <AnimatePresence>
        {showProfile && (
          <UserProfile
            isOpen={showProfile}
            onClose={() => setShowProfile(false)}
          />
        )}
      </AnimatePresence>
    </div>
  );
};

export default Dashboard;
