import React from 'react';
import { useTranslation } from 'react-i18next';

const LANGUAGES = [
  { code: 'en', label: '🇬🇧 English' },
  { code: 'hi', label: '🇮🇳 हिन्दी (Hindi)' },
  { code: 'ta', label: '🇮🇳 தமிழ் (Tamil)' },
  { code: 'ml', label: '🇮🇳 മലയാളം (Malayalam)' },
];

const LanguageSwitcher = ({ className = '' }) => {
  const { i18n } = useTranslation();

  const handleLanguageChange = (e) => {
    const lang = e.target.value;
    i18n.changeLanguage(lang);
    localStorage.setItem('cropguard_lang', lang);
  };

  return (
    <select
      value={i18n.language || 'en'}
      onChange={handleLanguageChange}
      aria-label="Select Language"
      className={`bg-slate-100 border border-slate-300 rounded-md px-2.5 py-1 text-xs font-semibold text-slate-800 outline-none focus:ring-2 focus:ring-emerald-500 ${className}`}
    >
      {LANGUAGES.map((lang) => (
        <option key={lang.code} value={lang.code}>
          {lang.label}
        </option>
      ))}
    </select>
  );
};

export default LanguageSwitcher;
