/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        finops: {
          bg: 'rgb(var(--color-bg) / <alpha-value>)',
          card: 'rgb(var(--color-card) / <alpha-value>)',
          cardHover: 'rgb(var(--color-card-hover) / <alpha-value>)',
          border: 'rgb(var(--color-border) / <alpha-value>)',
          borderHighlight: 'rgb(var(--color-border-highlight) / <alpha-value>)',
          primary: 'rgb(var(--color-primary) / <alpha-value>)',
          primaryGlow: 'var(--color-primary-glow)',
          accent: 'rgb(var(--color-accent) / <alpha-value>)',
          text: 'rgb(var(--color-text) / <alpha-value>)',
          textMuted: 'rgb(var(--color-text-muted) / <alpha-value>)',
          success: 'rgb(var(--color-success) / <alpha-value>)',
          warning: 'rgb(var(--color-warning) / <alpha-value>)',
          danger: 'rgb(var(--color-danger) / <alpha-value>)'
        }
      },
      boxShadow: {
        'glow': '0 0 20px -5px var(--color-primary-glow)',
        'glow-accent': '0 0 20px -5px var(--color-accent-glow)'
      }
    },
  },
  plugins: [],
}
