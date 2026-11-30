import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';


const STORAGE_KEY = 'vyaparvoice.profile';

export interface BusinessProfile {
  businessName: string;
  languageSet: boolean;
  onboarded: boolean;
}

interface ProfileContextValue {
  profile: BusinessProfile;
  setBusinessName: (name: string) => void;
  completeOnboarding: () => void;
  resetProfile: () => void;
}

const DEFAULT_PROFILE: BusinessProfile = { businessName: '', languageSet: false, onboarded: false };

const ProfileContext = createContext<ProfileContextValue | null>(null);

function readProfile(): BusinessProfile {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<BusinessProfile>;
      return { ...DEFAULT_PROFILE, ...parsed };
    }
  } catch {
    // ignore malformed storage
  }
  return DEFAULT_PROFILE;
}

export function ProfileProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState<BusinessProfile>(readProfile);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
    } catch {
      // storage unavailable
    }
  }, [profile]);

  const setBusinessName = useCallback((name: string) => {
    setProfile((p) => ({ ...p, businessName: name.trim() }));
  }, []);

  const completeOnboarding = useCallback(() => {
    setProfile((p) => ({ ...p, onboarded: true }));
  }, []);

  const resetProfile = useCallback(() => setProfile(DEFAULT_PROFILE), []);

  return (
    <ProfileContext.Provider value={{ profile, setBusinessName, completeOnboarding, resetProfile }}>
      {children}
    </ProfileContext.Provider>
  );
}

export function useProfile(): ProfileContextValue {
  const ctx = useContext(ProfileContext);
  if (!ctx) throw new Error('useProfile must be used inside ProfileProvider');
  return ctx;
}
