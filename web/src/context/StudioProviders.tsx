import type { PropsWithChildren } from 'react';
import { ThemeContext, useThemeValue } from './ThemeContext';
import { ClosetContext, useClosetValue } from './ClosetContext';

export function ThemeProvider({ children }: PropsWithChildren) {
  const value = useThemeValue();
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function ClosetProvider({ children }: PropsWithChildren) {
  const value = useClosetValue();
  return <ClosetContext.Provider value={value}>{children}</ClosetContext.Provider>;
}
