import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';

import LanguageSwitcher from '../components/LanguageSwitcher';
import { useSessionStore } from '../state/sessionStore';
import api from '../services/api';

const LoginScreen = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const setSession = useSessionStore((state) => state.setSession);

  // Local UI State
  const [phoneNumber, setPhoneNumber] = useState('');
  const [otp, setOtp] = useState('');
  
  // State Machine: 'IDLE' | 'OTP_REQUESTING' | 'OTP_SENT' | 'OTP_VERIFYING' | 'AUTH_ERROR'
  const [authStep, setAuthStep] = useState('IDLE');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  // --- Handlers ---

  const handleSendOtp = async (e) => {
    e.preventDefault();
    setError('');

    // Basic client-side validation (10-digit numeric)
    if (!/^\d{10}$/.test(phoneNumber)) {
      setError(t('login.invalidPhone'));
      return;
    }

    setIsSubmitting(true);
    setAuthStep('OTP_REQUESTING');

    try {
      // Architecture boundary: Delegate HTTP request to api.js
      // Note: Endpoint structure is an implementation detail to be aligned with backend contract
      await api.post('/auth/send-otp', { phoneNumber });
      
      setAuthStep('OTP_SENT');
    } catch (err) {
      setAuthStep('AUTH_ERROR');
      setError(t('errors.network'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    setError('');

    // Basic OTP validation
    if (otp.length < 4) {
      setError(t('login.invalidOtp'));
      return;
    }

    setIsSubmitting(true);
    setAuthStep('OTP_VERIFYING');

    try {
      // Architecture boundary: Delegate HTTP request to api.js
      const response = await api.post('/auth/verify-otp', { phoneNumber, otp });
      
      // Architecture boundary: Update global session state via sessionStore.js
      // The exact schema follows the backend authentication response contract
      setSession({
        authenticated: true,
        accessToken: response.data?.token || 'mock-token',
        user: response.data?.user || { phoneNumber },
      });

      // Enter authenticated Farmer workflow
      // Implementation recommendation: Route to field setup if no fields exist, otherwise diagnose
      navigate('/fields');
      
    } catch (err) {
      setAuthStep('AUTH_ERROR');
      setError(t('login.invalidOtp'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleReset = () => {
    setPhoneNumber('');
    setOtp('');
    setAuthStep('IDLE');
    setError('');
  };

  // --- Render ---

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-4 relative">
      {/* Architecture: Primary dialect selection available at login */}
      <div className="absolute top-4 right-4">
        <LanguageSwitcher />
      </div>

      <div className="w-full max-w-md bg-white rounded-lg shadow-md p-6 space-y-6">
        {/* App Identity */}
        <div className="text-center space-y-2">
          <h1 className="text-2xl font-bold text-green-700">{t('app.name')}</h1>
          <p className="text-gray-600 text-sm">{t('login.subtitle')}</p>
        </div>

        {/* Error Feedback */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-md text-sm" role="alert">
            {error}
          </div>
        )}

        {/* Step 1: Phone Number Input (IDLE, OTP_REQUESTING, OTP_SENT, AUTH_ERROR) */}
        {authStep === 'IDLE' || authStep === 'OTP_REQUESTING' || authStep === 'OTP_SENT' || authStep === 'AUTH_ERROR' ? (
          <form onSubmit={handleSendOtp} className="space-y-4">
            <div>
              <label htmlFor="phone" className="block text-sm font-medium text-gray-700 mb-1">
                {t('login.phoneNumber')}
              </label>
              <input
                id="phone"
                type="tel"
                inputMode="numeric"
                pattern="[0-9]{10}"
                maxLength={10}
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value.replace(/\D/g, ''))}
                placeholder={t('login.enterPhoneNumber')}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500 outline-none transition disabled:bg-gray-100"
                disabled={isSubmitting}
                required
              />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full bg-green-600 text-white py-2.5 px-4 rounded-md font-medium hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
            >
              {isSubmitting ? t('common.loading') : t('login.sendOtp')}
            </button>
          </form>
        ) : null}

        {/* Step 2: OTP Input (OTP_SENT, OTP_VERIFYING) */}
        {(authStep === 'OTP_SENT' || authStep === 'OTP_VERIFYING') && (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div>
              <label htmlFor="otp" className="block text-sm font-medium text-gray-700 mb-1">
                {t('login.otp')}
              </label>
              <input
                id="otp"
                type="text"
                inputMode="numeric"
                maxLength={6}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
                placeholder={t('login.enterOtp')}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500 outline-none transition tracking-widest text-center text-lg disabled:bg-gray-100"
                disabled={isSubmitting}
                required
                autoFocus
              />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full bg-green-600 text-white py-2.5 px-4 rounded-md font-medium hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
            >
              {isSubmitting ? t('common.loading') : t('login.verifyOtp')}
            </button>
            
            <div className="flex justify-between items-center pt-2">
              <button
                type="button"
                onClick={handleReset}
                disabled={isSubmitting}
                className="text-sm text-gray-600 hover:text-gray-800 font-medium underline"
              >
                {t('common.back')}
              </button>
              <button
                type="button"
                onClick={handleSendOtp}
                disabled={isSubmitting}
                className="text-sm text-green-600 hover:text-green-800 font-medium underline"
              >
                {t('login.resendOtp')}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

export default LoginScreen;