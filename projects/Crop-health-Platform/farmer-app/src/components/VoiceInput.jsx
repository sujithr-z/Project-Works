import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';

const VoiceInput = ({ onTranscript }) => {
  const { t, i18n } = useTranslation();
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState('');
  const recognitionRef = useRef(null);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
    };
  }, []);

  const toggleRecording = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Speech recognition is not supported in this browser. You can type symptom details directly.");
      return;
    }

    if (isRecording) {
      if (recognitionRef.current) recognitionRef.current.stop();
      setIsRecording(false);
      return;
    }

    const recognition = new SpeechRecognition();
    recognitionRef.current = recognition;

    const langMap = { en: 'en-IN', hi: 'hi-IN', ta: 'ta-IN', ml: 'ml-IN' };
    recognition.lang = langMap[i18n.language] || 'en-IN';
    recognition.interimResults = false;

    recognition.onstart = () => {
      setIsRecording(true);
    };

    recognition.onresult = (event) => {
      const text = event.results[0][0].transcript;
      setTranscript(text);
      if (onTranscript) onTranscript(text);
    };

    recognition.onerror = (event) => {
      console.warn('Speech recognition error:', event.error);
      setIsRecording(false);
    };

    recognition.onend = () => {
      setIsRecording(false);
    };

    recognition.start();
  };

  return (
    <div className="space-y-2">
      <button
        type="button"
        onClick={toggleRecording}
        className={`w-full py-2.5 px-3 rounded-lg text-xs font-semibold border flex items-center justify-center gap-2 transition-all ${
          isRecording
            ? 'bg-red-50 text-red-700 border-red-400 animate-pulse'
            : 'bg-gray-50 hover:bg-gray-100 text-gray-700 border-gray-300'
        }`}
      >
        <span>{isRecording ? '🔴' : '🎙️'}</span>
        <span>
          {isRecording
            ? 'Listening... Speak symptoms or crop issues now'
            : t('diagnose.voiceInput') || 'Voice Input (Speak Symptoms)'}
        </span>
      </button>

      {transcript && (
        <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-md text-xs text-slate-800">
          <strong className="text-slate-900">Voice transcript:</strong> "{transcript}"
        </div>
      )}
    </div>
  );
};

export default VoiceInput;
