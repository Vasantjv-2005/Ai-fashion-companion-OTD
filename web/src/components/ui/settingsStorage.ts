export interface UserSettings {
  measurementUnit: 'metric' | 'imperial';
  notifyWeather: boolean;
  notifyOccasions: boolean;
  notifySuggestions: boolean;
}

export const SETTINGS_STORAGE_KEY = 'otd_user_settings';
export const SETTINGS_UPDATED_EVENT = 'otd:settings-updated';

const DEFAULT_SETTINGS: UserSettings = {
  measurementUnit: 'metric',
  notifyWeather: true,
  notifyOccasions: true,
  notifySuggestions: true,
};

export function loadStoredSettings(): UserSettings {
  try {
    const raw = localStorage.getItem(SETTINGS_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      return {
        measurementUnit: parsed.measurementUnit === 'imperial' ? 'imperial' : 'metric',
        notifyWeather: typeof parsed.notifyWeather === 'boolean' ? parsed.notifyWeather : true,
        notifyOccasions: typeof parsed.notifyOccasions === 'boolean' ? parsed.notifyOccasions : true,
        notifySuggestions: typeof parsed.notifySuggestions === 'boolean' ? parsed.notifySuggestions : true,
      };
    }
  } catch (err) {
    console.warn('Failed to parse otd_user_settings from localStorage:', err);
  }
  return DEFAULT_SETTINGS;
}

