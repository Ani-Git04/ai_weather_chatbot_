// src/components/VoiceInput.js
import React, { useState, useEffect, useRef, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Mic, MicOff, Volume2 } from "lucide-react";

const LANGUAGE_MAP = { ja: "ja-JP", en: "en-US", zh: "zh-CN", "zh-CN": "zh-CN", "zh-TW": "zh-TW" };

const VoiceInput = ({
  onVoiceInput,                // (text, true) -> set search bar + run search
  isEnabled = true,
  language = "auto",           // "auto" | "ja" | "en"
  silenceTimeoutMs = 3000,     // commit after 3s of silence (increased from 2s)
  maxDurationMs = 60000,       // hard stop after 60s just in case
  compact = false,             // compact mode - just show mic button
  onListeningChange = null,    // callback for listening state changes
  onTranscriptionUpdate = null, // callback for transcription updates (for input field)
  manualSubmit = false,        // if true, don't auto-commit on silence
  externalStop = false,        // external trigger to stop recording
}) => {
  const [isListening, setIsListening] = useState(false);
  const [isSupported, setIsSupported] = useState(false);
  const [bubble, setBubble] = useState(""); // visual only
  const [error, setError] = useState(null);
  const [audioLevel, setAudioLevel] = useState(0); // Audio level for visual feedback
  const [hasDetectedSpeech, setHasDetectedSpeech] = useState(false); // Track if we've detected any speech

  const recognitionRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const microphoneRef = useRef(null);
  const dataArrayRef = useRef(null);
  const animationFrameRef = useRef(null);
  const startingRef = useRef(false);
  const silenceTimerRef = useRef(null);
  const hardStopTimerRef = useRef(null);
  const langTriedRef = useRef([]);
  const userWantsListeningRef = useRef(false);
  const retryCountRef = useRef(0);
  const maxRetries = 3;
  const bestResultRef = useRef({ text: "", confidence: 0, lang: "" }); // Track best result from both languages

  // Build recognition
  useEffect(() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      setIsSupported(false);
      setError("お使いのブラウザは音声認識をサポートしていません");
      return;
    }
    setIsSupported(true);

    // Primary recognition instance
    const rec = new SR();
    rec.continuous = true;         
    rec.interimResults = true; 
    rec.maxAlternatives = 1;
    
    // For auto mode, try Japanese first (more common for this app)
    // We'll intelligently switch to English if needed
    if (language === "auto") {
      rec.lang = LANGUAGE_MAP.ja; // Start with Japanese
    } else {
      rec.lang = LANGUAGE_MAP[language] || LANGUAGE_MAP.ja;
    }

    rec.onstart = () => {
      setError(null);
      setIsListening(true);
      setHasDetectedSpeech(false);
      bestResultRef.current = { text: "", confidence: 0, lang: "" }; // Reset best result
      if (onListeningChange) onListeningChange(true);
      setBubble("");
      startingRef.current = false;
      retryCountRef.current = 0;

      if (hardStopTimerRef.current) clearTimeout(hardStopTimerRef.current);
      hardStopTimerRef.current = setTimeout(() => {
        // Hard stop if something goes wrong
        commitAndStop();
      }, maxDurationMs);
      // Only start silence timer if not in manual submit mode
      if (!manualSubmit) {
        kickSilenceTimer(); // start silence window
      }
    };

    rec.onresult = (e) => {
      let finalChunk = "";
      let interimChunk = "";
      let maxConfidence = 0;

      for (let i = e.resultIndex; i < e.results.length; i++) {
        const result = e.results[i][0];
        const text = result.transcript;
        const confidence = result.confidence || 0.5;
        maxConfidence = Math.max(maxConfidence, confidence);
        
        if (e.results[i].isFinal) finalChunk += text;
        else interimChunk += text;
      }

      // Mark that we've detected speech
      if (finalChunk || interimChunk) {
        setHasDetectedSpeech(true);
      }

      // Track best result (prefer higher confidence or longer text)
      const preview = (finalChunk || interimChunk || "").trim();
      if (preview) {
        const currentLang = rec.lang;
        const currentLength = preview.length;
        const currentConf = maxConfidence;
        
        // In auto mode, if confidence is very low and we're on Japanese, try switching to English
        if (language === "auto" && currentLang === LANGUAGE_MAP.ja && currentConf < 0.3 && !bestResultRef.current.text) {
          // Low confidence on Japanese - try English
          setTimeout(() => {
            if (userWantsListeningRef.current && isListening) {
              try {
                rec.stop();
                rec.lang = LANGUAGE_MAP.en;
                setTimeout(() => rec.start(), 200);
              } catch {}
            }
          }, 500);
        }
        
        // Update best result if this is better
        if (currentLength > bestResultRef.current.text.length || 
            (currentLength === bestResultRef.current.text.length && currentConf > bestResultRef.current.confidence)) {
          bestResultRef.current = {
            text: preview,
            confidence: currentConf,
            lang: currentLang
          };
        }
        
        // Always show the best result we have
        setBubble(bestResultRef.current.text);
        // Notify parent of transcription update (for input field)
        if (onTranscriptionUpdate) {
          onTranscriptionUpdate(bestResultRef.current.text);
        }
      }

      // Reset silence timer on any speech activity (only if not manual submit mode)
      // In manual submit mode, don't use silence timer at all - recording continues until user stops
      if (!manualSubmit) {
        kickSilenceTimer();
      }
    };

    rec.onerror = (e) => {
      console.log("Speech recognition error:", e.error);
      
      // Don't treat "no-speech" as a critical error if we haven't started yet
      if (e.error === "no-speech" && !hasDetectedSpeech && retryCountRef.current < maxRetries) {
        retryCountRef.current++;
        // Wait a bit and try again
        setTimeout(() => {
          if (userWantsListeningRef.current && !isListening) {
            try {
              recognitionRef.current?.start();
            } catch (err) {
              console.log("Retry start failed:", err);
            }
          }
        }, 500);
        return;
      }

      // Auto-fallback to the other language in "auto" mode for early end errors
      if (
        language === "auto" &&
        (e.error === "no-speech" || e.error === "aborted" || e.error === "network") &&
        retryCountRef.current < maxRetries &&
        !hasDetectedSpeech
      ) {
        attemptAutoFallback();
        return;
      }

      let msg = "音声認識でエラーが発生しました";
      if (e.error === "no-speech") {
        if (hasDetectedSpeech) {
          // If we detected speech before, this might just be silence - don't show error
          return;
        }
        msg = "音声が検出されませんでした。もう一度お試しください";
      } else if (e.error === "audio-capture") {
        msg = "マイクにアクセスできません。マイクの接続を確認してください";
      } else if (e.error === "not-allowed") {
        msg = "マイクの使用が許可されていません。ブラウザの設定でマイクを許可してください";
      } else if (e.error === "network") {
        msg = "ネットワークエラーが発生しました。接続を確認してください";
      } else if (e.error === "aborted") {
        // Don't show error for aborted - it's usually intentional
        return;
      }

      setError(msg);
      setTimeout(() => setError(null), 3000);
      cleanupTimers();
      setIsListening(false);
      if (onListeningChange) onListeningChange(false);
      startingRef.current = false;
      userWantsListeningRef.current = false;
    };

    rec.onend = () => {
      setIsListening(false);
      if (onListeningChange) onListeningChange(false);
      startingRef.current = false;
      // In manual submit mode, don't auto-restart - wait for user to explicitly stop
      if (userWantsListeningRef.current && !manualSubmit) {
        tryRestart();
      } else {
        cleanupTimers();
      }
    };

    recognitionRef.current = rec;

    return () => {
      try {
        rec.onresult = rec.onstart = rec.onend = rec.onerror = null;
        rec.abort();
        rec.stop();
      } catch {}
      
      cleanupTimers();
      stopAudioMonitoring();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language, maxDurationMs, silenceTimeoutMs]);

  // Audio level monitoring
  const startAudioMonitoring = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 44100
        } 
      });
      
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const analyser = audioContext.createAnalyser();
      const microphone = audioContext.createMediaStreamSource(stream);
      
      analyser.fftSize = 256;
      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);
      
      microphone.connect(analyser);
      
      audioContextRef.current = audioContext;
      analyserRef.current = analyser;
      microphoneRef.current = microphone;
      dataArrayRef.current = dataArray;
      
      const updateAudioLevel = () => {
        if (!analyserRef.current || !dataArrayRef.current) return;
        
        analyserRef.current.getByteFrequencyData(dataArrayRef.current);
        
        // Calculate average audio level
        let sum = 0;
        for (let i = 0; i < dataArrayRef.current.length; i++) {
          sum += dataArrayRef.current[i];
        }
        const average = sum / dataArrayRef.current.length;
        const normalizedLevel = Math.min(average / 128, 1); // Normalize to 0-1
        
        setAudioLevel(normalizedLevel);
        
        animationFrameRef.current = requestAnimationFrame(updateAudioLevel);
      };
      
      updateAudioLevel();
    } catch (err) {
      console.log("Audio monitoring failed:", err);
      // Don't fail if audio monitoring doesn't work - it's just for visual feedback
    }
  }, []);

  const stopAudioMonitoring = useCallback(() => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }
    
    if (microphoneRef.current) {
      try {
        microphoneRef.current.disconnect();
      } catch {}
      microphoneRef.current = null;
    }
    
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    
    analyserRef.current = null;
    dataArrayRef.current = null;
    setAudioLevel(0);
  }, []);

  const cleanupTimers = () => {
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    if (hardStopTimerRef.current) clearTimeout(hardStopTimerRef.current);
  };

  const kickSilenceTimer = () => {
    // Don't start silence timer in manual submit mode - recording should continue until user stops
    if (manualSubmit) return;
    
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    silenceTimerRef.current = setTimeout(() => {
      // 3s of silence -> commit and stop (only in auto-submit mode)
      commitAndStop();
    }, silenceTimeoutMs);
  };

  const ensureHttpsOrLocalhost = () => {
    const { protocol, hostname } = window.location;
    if (protocol === "https:" || hostname === "localhost" || hostname === "127.0.0.1") return true;
    setError("音声入力にはHTTPSまたはlocalhostが必要です");
    setTimeout(() => setError(null), 3000);
    return false;
  };

  const warmupMic = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        } 
      });
      // Don't close the stream immediately - we'll use it for monitoring
      return true;
    } catch (err) {
      console.error("Microphone access error:", err);
      setError("マイクの権限が必要です。ブラウザの設定でマイクを許可してください");
      setTimeout(() => setError(null), 3000);
      return false;
    }
  }, []);

  const setRecLang = (bcp47) => {
    if (recognitionRef.current) recognitionRef.current.lang = bcp47;
  };

  const safeStart = useCallback(async () => {
    if (!isSupported || !isEnabled || isListening || startingRef.current) return;
    if (!ensureHttpsOrLocalhost()) return;

    startingRef.current = true;
    userWantsListeningRef.current = true;

    const ok = await warmupMic();
    if (!ok) {
      startingRef.current = false;
      userWantsListeningRef.current = false;
      return;
    }

    // Start audio monitoring for visual feedback
    startAudioMonitoring();

    // Language selection for this attempt
    if (language === "auto") {
      // In auto mode, we'll use dual recognition (both languages simultaneously)
      setRecLang(LANGUAGE_MAP.ja); // Primary: Japanese
      langTriedRef.current = ["ja-JP", "en-US"]; // Mark both as available
    } else {
      setRecLang(LANGUAGE_MAP[language] || "ja-JP");
      langTriedRef.current = [];
    }

    // Small delay to ensure everything is ready
    await new Promise(resolve => setTimeout(resolve, 100));

    try {
      recognitionRef.current?.start();
    } catch (err) {
      console.log("Start error:", err);
      startingRef.current = false;
      userWantsListeningRef.current = false;
      stopAudioMonitoring();
      // If already started, that's okay - don't show error
      if (err.message && !err.message.includes("already started")) {
        setError("音声認識の開始に失敗しました。もう一度お試しください");
        setTimeout(() => setError(null), 2500);
      }
    }
  }, [isEnabled, isListening, isSupported, language, warmupMic, startAudioMonitoring, stopAudioMonitoring]);

  const safeStop = useCallback(() => {
    userWantsListeningRef.current = false;
    stopAudioMonitoring();
    try {
      recognitionRef.current?.stop();
      recognitionRef.current?.abort();
    } catch {}
    
    cleanupTimers();
  }, [stopAudioMonitoring]);

  const tryRestart = () => {
    setTimeout(() => {
      if (!userWantsListeningRef.current) return;
      try {
        recognitionRef.current?.start();
      } catch {}
    }, 200); // Slightly longer delay for better reliability
  };

  const attemptAutoFallback = () => {
    if (language !== "auto") return;
    const tried = langTriedRef.current;
    const current = recognitionRef.current?.lang;
    if (!current) return;

    if (!tried.includes(current)) tried.push(current);
    if (tried.length === 1) {
      const other = current === "ja-JP" ? "en-US" : "ja-JP";
      setRecLang(other);
      tried.push(other);
      tryRestart();
      return;
    }
    // tried both
    if (retryCountRef.current < maxRetries) {
      retryCountRef.current++;
      setTimeout(() => {
        if (userWantsListeningRef.current) {
          tryRestart();
        }
      }, 1000);
      return;
    }
    setError("音声が検出されませんでした。もう一度お試しください");
    setTimeout(() => setError(null), 3000);
    userWantsListeningRef.current = false;
    cleanupTimers();
  };

  // Commit the last seen bubble and stop listening
  const commitAndStop = () => {
    // Use best result if available, otherwise use bubble
    const bestText = bestResultRef.current.text || bubble;
    const text = (bestText || "").trim();
    if (text) {
      // In manual submit mode, don't auto-send, just stop and keep text
      if (manualSubmit) {
        safeStop();
        // Keep the text in bubble for parent to read - don't clear it
        // The parent will handle sending when user clicks send button
      } else {
        // Auto-send mode
        onVoiceInput?.(text, true); // true indicates it's voice input
        setBubble("");
        if (onTranscriptionUpdate) onTranscriptionUpdate("");
        safeStop();
      }
    } else {
      safeStop();
      // In manual submit mode, keep bubble if there's any text
      if (!manualSubmit) {
        setBubble("");
        if (onTranscriptionUpdate) onTranscriptionUpdate("");
      }
    }
  };

  // Stop recording without committing (for manual submit)
  const stopRecording = () => {
    // Clear silence timer when manually stopping
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    safeStop();
    // Keep the bubble text so parent can use it
  };

  // Handle external stop trigger
  useEffect(() => {
    if (externalStop && isListening) {
      safeStop();
      // Don't clear bubble in manual submit mode - let parent use it
      if (!manualSubmit) {
        setBubble("");
        if (onTranscriptionUpdate) onTranscriptionUpdate("");
      }
    }
  }, [externalStop, isListening, manualSubmit, safeStop]);

  // Stop when tab hidden
  useEffect(() => {
    const onVis = () => {
      if (document.hidden && isListening) {
        if (manualSubmit) {
          safeStop(); // Just stop, don't commit
        } else {
          commitAndStop();
        }
      }
    };
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, [isListening, manualSubmit]); // commitAndStop is stable via refs/closures

  // Toggle listening - start on click, stop only if not manual submit mode
  const toggleListening = () => {
    if (isListening) {
      if (manualSubmit) {
        // In manual mode, just stop without committing
        safeStop();
      } else {
        commitAndStop();
      }
    } else {
      safeStart();
    }
  };

  // TTS helper (optional)
  const speakText = (text) => {
    if (!("speechSynthesis" in window)) return;
    const utterance = new SpeechSynthesisUtterance(text);
    const langCode = language === "auto" ? "ja-JP" : (LANGUAGE_MAP[language] || "ja-JP");
    utterance.lang = langCode;
    utterance.rate = 0.95;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
  };

  if (!isSupported) {
    return (
      <div className="text-center text-white/60 font-noto">
        <p className="text-sm">音声入力はサポートされていません</p>
      </div>
    );
  }

  // Compact mode - just mic button (starts recording, doesn't stop)
  if (compact) {
    const handleMicClick = () => {
      if (!isListening) {
        // Start recording automatically
        safeStart();
      }
      // If already listening, do nothing - submit button will handle stopping
    };

    return (
      <motion.button
        onClick={handleMicClick}
        disabled={!isEnabled || isListening}
        whileHover={{ scale: isListening ? 1 : 1.05 }}
        whileTap={{ scale: isListening ? 1 : 0.95 }}
        className={`relative w-12 h-12 rounded-full transition-all duration-300 flex items-center justify-center ${
          isListening ? "bg-orange-500 hover:bg-orange-600 recording-pulse cursor-not-allowed" : "bg-orange-400 hover:bg-orange-500"
        } ${!isEnabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"} text-white shadow-lg`}
        title={isListening ? "録音中..." : "録音を開始"}
      >
        <Mic className="w-5 h-5" />
        {isListening && (
          <>
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              className="absolute -top-1 -right-1 w-3 h-3 bg-red-400 rounded-full"
            />
            {/* Audio level indicator */}
            <div className="absolute inset-0 rounded-full overflow-hidden">
              <motion.div
                className="bg-green-400/50"
                style={{
                  width: `${audioLevel * 100}%`,
                  height: `${audioLevel * 100}%`,
                  borderRadius: '50%',
                }}
                animate={{
                  scale: [1, 1.2, 1],
                }}
                transition={{
                  repeat: Infinity,
                  duration: 0.5,
                }}
              />
            </div>
          </>
        )}
      </motion.button>
    );
  }

  return (
    <div className="flex flex-col items-center space-y-4">
      {/* Voice Input Button */}
      <div className="flex items-center space-x-4">
        <motion.button
          onClick={toggleListening}
          disabled={!isEnabled}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          className={`relative p-4 rounded-full transition-all duration-300 ${
            isListening ? "bg-red-500 hover:bg-red-600 recording-pulse" : "bg-blue-500 hover:bg-blue-600"
          } ${!isEnabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"} text-white shadow-lg`}
        >
          {isListening ? <MicOff className="w-6 h-6" /> : <Mic className="w-6 h-6" />}
          {isListening && (
            <>
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                className="absolute -top-1 -right-1 w-3 h-3 bg-red-400 rounded-full"
              />
              {/* Audio level indicator */}
              <div className="absolute inset-0 rounded-full overflow-hidden pointer-events-none">
                <motion.div
                  className="bg-green-400/30"
                  style={{
                    width: `${Math.max(audioLevel * 120, 100)}%`,
                    height: `${Math.max(audioLevel * 120, 100)}%`,
                    borderRadius: '50%',
                    transform: 'translate(-50%, -50%)',
                    top: '50%',
                    left: '50%',
                  }}
                  animate={{
                    scale: [1, 1 + audioLevel * 0.3, 1],
                  }}
                  transition={{
                    repeat: Infinity,
                    duration: 0.3,
                  }}
                />
              </div>
            </>
          )}
        </motion.button>

        {/* Text-to-speech button */}
        <motion.button
          onClick={() =>
            speakText(language === "en" ? "Hello! How can I help you?" : "こんにちは。何かお手伝いできることはありますか？")
          }
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          className="p-3 bg-purple-500 hover:bg-purple-600 text-white rounded-full transition-colors duration-200 shadow-lg"
          title="音声で挨拶"
        >
          <Volume2 className="w-5 h-5" />
        </motion.button>
      </div>

      {/* Status Bubble (visual only; NOT committed until silence) */}
      <AnimatePresence>
        {(isListening || bubble || error) && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="text-center max-w-md"
          >
            {error ? (
              <div className="bg-red-500/90 text-white px-4 py-2 rounded-lg backdrop-blur-sm">
                <p className="text-sm font-noto">{error}</p>
              </div>
            ) : isListening ? (
              <div className="bg-blue-500/90 text-white px-4 py-2 rounded-lg backdrop-blur-sm">
                <div className="flex items-center justify-center space-x-2">
                  <motion.div
                    animate={{ scale: [1, 1.2, 1] }}
                    transition={{ repeat: Infinity, duration: 1.5 }}
                    className="w-2 h-2 bg-white rounded-full"
                  />
                  <p className="text-sm font-noto">{bubble || "聞いています..."}</p>
                </div>
                {/* Audio level bar */}
                {audioLevel > 0 && (
                  <div className="mt-2 h-1 bg-white/30 rounded-full overflow-hidden">
                    <motion.div
                      className="h-full bg-white rounded-full"
                      style={{ width: `${audioLevel * 100}%` }}
                      animate={{ width: `${audioLevel * 100}%` }}
                      transition={{ duration: 0.1 }}
                    />
                  </div>
                )}
              </div>
            ) : bubble ? (
              <div className="bg-green-500/90 text-white px-4 py-2 rounded-lg backdrop-blur-sm">
                <p className="text-sm font-noto">{bubble}</p>
              </div>
            ) : null}
          </motion.div>
        )}
      </AnimatePresence>

      {!isListening && !error && !compact && (
        <div className="text-center text-white/60 font-noto">
          <p className="text-sm">
            {manualSubmit 
              ? "🎤 録音中... 送信ボタンを押して送信してください" 
              : "🎤 話し終えて3秒静かになると検索に送信されます"}
          </p>
          <p className="text-xs mt-1">
            {language === "en" ? "English supported" : language === "auto" ? "日本語・英語 自動認識" : "日本語対応"}
          </p>
        </div>
      )}
    </div>
  );
};

export default VoiceInput;
