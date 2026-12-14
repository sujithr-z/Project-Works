import { create } from 'zustand';

const STORAGE_KEY = 'cropguard_farmer_session';

const getInitialSession = () => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw);
  } catch (e) {
    console.error('Failed to load session:', e);
  }
  return {
    authenticated: false,
    accessToken: null,
    user: {
      farmer_id: '001',
      full_name: 'John Doe',
      phone: '+91 98765 43210',
      region: 'Kerala Sector — North',
    },
  };
};

export const useSessionStore = create((set) => ({
  session: getInitialSession(),
  setSession: (newSession) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(newSession));
    } catch (e) {
      console.error('Failed to persist session:', e);
    }
    set({ session: newSession });
  },
  clearSession: () => {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch (e) {
      console.error('Failed to clear session:', e);
    }
    set({
      session: {
        authenticated: false,
        accessToken: null,
        user: null,
      },
    });
  },
}));
