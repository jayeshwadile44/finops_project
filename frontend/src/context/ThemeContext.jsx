import React, { createContext, useContext, useState, useEffect } from 'react';

const ThemeContext = createContext();

export const useTheme = () => useContext(ThemeContext);

export const ThemeProvider = ({ children }) => {
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('finops-theme') || 'dark';
  });

  useEffect(() => {
    localStorage.setItem('finops-theme', theme);
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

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
