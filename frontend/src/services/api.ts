import axios from 'axios';
import { supabase } from '../lib/supabase';

const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').trim();
const baseURL = rawBaseUrl.replace(/\/+$/, '');

const api = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 180000,
});

// Attach the current Supabase access token to every request.
api.interceptors.request.use(async (config) => {
  const {
    data: { session },
    error,
  } = await supabase.auth.getSession();

  if (error) {
    throw error;
  }

  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }

  return config;
});

export default api;
