import { useState, useLayoutEffect } from 'react';
import { ThemeContext } from './theme';

export const ThemeProvider = ({ children, username }) => {
  const key = 'finops-theme-' + username;
  const [theme, changeTheme] = useState(() => {
    let saved = null;
    try { saved = localStorage.getItem(key); } catch { /* storage can be blocked */ }
    if (saved) return saved === 'light' ? 'light' : 'dark';
    return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  });
  useLayoutEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try { localStorage.setItem(key, theme); } catch { /* preference stays for this visit */ }
  }, [theme, key]);
  return <ThemeContext.Provider value={{ theme, changeTheme }}>{children}</ThemeContext.Provider>;
};
