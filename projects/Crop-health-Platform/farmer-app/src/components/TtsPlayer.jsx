import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';

const TtsPlayer = ({ audioUrl, text, title }) => {
  const { t, i18n } = useTranslation();
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef(null);

  useEffect(() => {
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
      if (audioRef.current) {
        audioRef.current.pause();
      }
    };
  }, []);

  const handleTogglePlay = () => {
    if (isPlaying) {
      if (audioRef.current) audioRef.current.pause();
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      setIsPlaying(false);
      return;
    }

    // Try HTML5 Audio if valid audioUrl provided
    if (audioUrl) {
      if (!audioRef.current) {
        audioRef.current = new Audio(audioUrl);
        audioRef.current.onended = () => setIsPlaying(false);
        audioRef.current.onerror = () => {
          console.warn('Audio stream error, falling back to Web Speech synthesis');
          playWebSpeech();
        };
      }
      audioRef.current.play().then(() => {
        setIsPlaying(true);
      }).catch(() => {
        playWebSpeech();
      });
    } else {
      playWebSpeech();
    }
  };

  const playWebSpeech = () => {
    if (!('speechSynthesis' in window)) {
      alert('Audio speech playback is not supported on this browser.');
      return;
    }

    window.speechSynthesis.cancel();
    const spokenText =
      text ||
      'Urgent Agricultural Disease Warning. A confirmed disease risk has been detected in your agricultural sector. Required actions: Apply protective organic fungicide spray immediately, isolate infected plant debris, and inspect your crops daily.';

    const utterance = new SpeechSynthesisUtterance(spokenText);
    const langMap = { en: 'en-IN', hi: 'hi-IN', ta: 'ta-IN', ml: 'ml-IN' };
    utterance.lang = langMap[i18n.language] || 'en-IN';
    utterance.rate = 0.92;
    utterance.pitch = 1.0;

    utterance.onstart = () => setIsPlaying(true);
    utterance.onend = () => setIsPlaying(false);
    utterance.onerror = () => setIsPlaying(false);

    window.speechSynthesis.speak(utterance);
  };

  return (
    <div className="w-full">
      <button
        type="button"
        onClick={handleTogglePlay}
        className={`w-full py-3 px-4 rounded-xl text-xs font-bold flex items-center justify-center gap-2.5 transition-all shadow-sm ${
          isPlaying
            ? 'bg-emerald-600 text-white shadow-emerald-200 ring-2 ring-emerald-500'
            : 'bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-300'
        }`}
      >
        <span className="text-base">{isPlaying ? '⏸️' : '🔊'}</span>
        <span>
          {isPlaying
            ? 'Playing Voice Advisory Broadcast...'
            : title || t('alerts.playAudio') || 'Listen to Voice Advisory (Audio Broadcast)'}
        </span>
        {isPlaying && (
          <span className="flex gap-0.5 items-end h-3 ml-1">
            <span className="w-0.5 h-full bg-white animate-bounce" style={{ animationDelay: '0ms' }} />
            <span className="w-0.5 h-2/3 bg-white animate-bounce" style={{ animationDelay: '150ms' }} />
            <span className="w-0.5 h-4/5 bg-white animate-bounce" style={{ animationDelay: '300ms' }} />
          </span>
        )}
      </button>
    </div>
  );
};

export default TtsPlayer;
