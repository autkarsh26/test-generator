/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Sora', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
        display: ['Clash Display', 'Sora', 'sans-serif'],
      },
      colors: {
        brand: {
          50: '#eef5ff',
          100: '#d9e8ff',
          200: '#bcd5ff',
          300: '#8eb8ff',
          400: '#598dff',
          500: '#3366ff',
          600: '#1a44f5',
          700: '#1333e0',
          800: '#152bb5',
          900: '#172a8e',
          950: '#111a55',
        },
        surface: {
          900: '#0a0b0f',
          800: '#0f1117',
          750: '#13161e',
          700: '#181c27',
          600: '#1e2333',
          500: '#252b3d',
          400: '#2e3650',
        },
        accent: {
          cyan: '#00d4ff',
          green: '#00e87a',
          amber: '#ffb347',
          red: '#ff4d6d',
          purple: '#b24bff',
        },
      },
      animation: {
        'fade-up': 'fadeUp 0.4s ease forwards',
        'fade-in': 'fadeIn 0.3s ease forwards',
        'pulse-slow': 'pulse 3s ease-in-out infinite',
        'shimmer': 'shimmer 1.5s linear infinite',
        'typing': 'typing 1s steps(3) infinite',
      },
      keyframes: {
        fadeUp: {
          '0%': { opacity: 0, transform: 'translateY(12px)' },
          '100%': { opacity: 1, transform: 'translateY(0)' },
        },
        fadeIn: {
          '0%': { opacity: 0 },
          '100%': { opacity: 1 },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        typing: {
          '0%': { content: '.' },
          '33%': { content: '..' },
          '66%': { content: '...' },
        }
      },
    },
  },
  plugins: [],
}
