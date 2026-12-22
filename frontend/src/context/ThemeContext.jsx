import { useState, useEffect } from 'react';
import { ThemeContext } from './theme';

export const ThemeProvider = ({ children, username }) => {
  const key = 'finops-theme-' + username;
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem(key) || 'dark';
  });

  useEffect(() => {
    localStorage.setItem(key, theme);
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme,key]);

  // Support changing theme via a function
  const changeTheme = (newTheme) => {
    setTheme(newTheme);
  };

  return (
    <ThemeContext.Provider value={{ theme, changeTheme }}>
      {children}
    </ThemeContext.Provider>
  );
};
