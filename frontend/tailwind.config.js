/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#080a07',
          900: '#0d100b',
          850: '#11150f',
          800: '#151a13',
          700: '#1d241a',
          600: '#283224',
        },
      },
      fontFamily: {
        sans: [
          '"Inter"',
          '"Segoe UI"',
          'system-ui',
          '-apple-system',
          '"Helvetica Neue"',
          'Arial',
          'sans-serif',
        ],
      },
      boxShadow: {
        glow: '0 0 60px -20px rgba(163, 230, 53, 0.35)',
      },
      keyframes: {
        'fade-up': {
          from: { opacity: '0', transform: 'translateY(10px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        'fade-up': 'fade-up 0.35s ease-out both',
      },
    },
  },
  plugins: [],
};
