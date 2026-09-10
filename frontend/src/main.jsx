import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Added cache buster to force Vite to reload the CSS after earlier PostCSS crash
import './index.css?v=2'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
