/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: '#0a0a0f',
        card: 'rgba(255, 255, 255, 0.03)',
        border: 'rgba(255, 255, 255, 0.1)',
        primary: {
          DEFAULT: '#3b82f6', // Blue
          glow: 'rgba(59, 130, 246, 0.5)',
        },
        risk: {
          high: '#ef4444', // Red
          medium: '#f59e0b', // Yellow
          low: '#10b981', // Green
        }
      },
      animation: {
        'gradient-x': 'gradient-x 15s ease infinite',
        'shimmer': 'shimmer 2s linear infinite',
      },
      keyframes: {
        'gradient-x': {
          '0%, 100%': {
            'background-size': '200% 200%',
            'background-position': 'left center'
          },
          '50%': {
            'background-size': '200% 200%',
            'background-position': 'right center'
          }
        },
        'shimmer': {
          '100%': {
            'transform': 'translateX(100%)',
          },
        },
      }
    },
  },
  plugins: [],
}
