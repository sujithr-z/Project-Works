import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Lang = "en" | "hi" | "mr";

export const LANGS: { code: Lang; label: string; native: string }[] = [
  { code: "en", label: "English", native: "English" },
  { code: "hi", label: "Hindi", native: "हिन्दी" },
  { code: "mr", label: "Marathi", native: "मराठी" },
];

const DICT = {
  home: { en: "Home", hi: "होम", mr: "होम" },
  diagnose: { en: "Diagnose", hi: "जाँच", mr: "तपासणी" },
  history: { en: "History", hi: "इतिहास", mr: "इतिहास" },
  alerts: { en: "Alerts", hi: "चेतावनी", mr: "सूचना" },
  fields: { en: "Fields", hi: "खेत", mr: "शेत" },
  diagnoseCrop: { en: "Diagnose crop", hi: "फसल की जाँच करें", mr: "पीक तपासा" },
  whatsHappening: {
    en: "What is happening to my crops?",
    hi: "मेरी फसल में क्या हो रहा है?",
    mr: "माझ्या पिकात काय चालले आहे?",
  },
  nextStep: { en: "What should I do next?", hi: "अब मुझे क्या करना चाहिए?", mr: "आता काय करावे?" },
  aiDetected: { en: "AI detected", hi: "AI ने पहचाना", mr: "AI ने ओळखले" },
  pendingExpert: {
    en: "Pending expert validation",
    hi: "विशेषज्ञ जाँच बाकी",
    mr: "तज्ज्ञ तपासणी बाकी",
  },
  expertVerified: { en: "Expert verified", hi: "विशेषज्ञ द्वारा प्रमाणित", mr: "तज्ज्ञ प्रमाणित" },
  offline: {
    en: "You're offline. Your observation will be uploaded automatically when connection returns.",
    hi: "आप ऑफ़लाइन हैं। कनेक्शन आते ही आपका अवलोकन अपने आप अपलोड हो जाएगा।",
    mr: "तुम्ही ऑफलाइन आहात. कनेक्शन आल्यावर तुमचे निरीक्षण आपोआप अपलोड होईल.",
  },
  advisory: { en: "Verified advisory", hi: "प्रमाणित सलाह", mr: "प्रमाणित सल्ला" },
} as const;

export type Key = keyof typeof DICT;

const Ctx = createContext<{ lang: Lang; setLang: (l: Lang) => void; t: (k: Key) => string }>({
  lang: "en",
  setLang: () => {},
  t: (k) => DICT[k].en,
});

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>("en");
  useEffect(() => {
    const stored = window.localStorage.getItem("chs-lang") as Lang | null;
    if (stored) setLang(stored);
  }, []);
  const update = (l: Lang) => {
    setLang(l);
    window.localStorage.setItem("chs-lang", l);
  };
  return (
    <Ctx.Provider value={{ lang, setLang: update, t: (k) => DICT[k][lang] }}>
      {children}
    </Ctx.Provider>
  );
}

export const useLang = () => useContext(Ctx);
