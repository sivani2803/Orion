import { create } from 'zustand';
import { authService } from '@/services/authService';
import { getAuthToken, registerUnauthorizedHandler, setAuthToken } from '@/services/apiClient';
import { useAudioStore } from '@/stores/audioStore';
import type { LoginPayload, RegisterPayload, UserResponse } from '@/types/api';

interface AuthState {
  user: UserResponse | null;
  token: string | null;
  isInitialized: boolean;
  isLoading: boolean;
  initialize: () => Promise<void>;
  login: (payload: LoginPayload) => Promise<UserResponse>;
  register: (payload: RegisterPayload) => Promise<UserResponse>;
  refreshUser: () => Promise<void>;
  logout: () => void;
  setUser: (user: UserResponse) => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  token: getAuthToken(),
  isInitialized: false,
  isLoading: false,

  initialize: async () => {
    if (get().isInitialized) return;
    registerUnauthorizedHandler(() => {
      set({ user: null, token: null });
    });

    const token = getAuthToken();
    if (!token) {
      set({ user: null, token: null, isInitialized: true });
      return;
    }

    set({ isLoading: true });
    try {
      const user = await authService.me();
      set({ user, token, isInitialized: true, isLoading: false });
    } catch {
      setAuthToken(null);
      set({ user: null, token: null, isInitialized: true, isLoading: false });
    }
  },

  login: async (payload) => {
    set({ isLoading: true });
    try {
      const resp = await authService.login(payload);
      setAuthToken(resp.access_token);
      set({ user: resp.user, token: resp.access_token, isInitialized: true, isLoading: false });
      return resp.user;
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  register: async (payload) => {
    set({ isLoading: true });
    try {
      const resp = await authService.register(payload);
      setAuthToken(resp.access_token);
      set({ user: resp.user, token: resp.access_token, isInitialized: true, isLoading: false });
      return resp.user;
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  refreshUser: async () => {
    if (!getAuthToken()) return;
    const user = await authService.me();
    set({ user });
  },

  logout: () => {
    useAudioStore.getState().stopAndReset();
    setAuthToken(null);
    set({ user: null, token: null });
  },

  setUser: (user) => set({ user }),
}));
