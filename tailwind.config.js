/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        'shala-primary': {
          DEFAULT: '#4BA111',
          50: '#eefcf0',
          100: '#d7f6d9',
          200: '#b4ecb9',
          300: '#83da8c',
          400: '#4fae5b',
          500: '#4BA111',
          600: '#2b842a',
          700: '#256826',
          800: '#225224',
          900: '#1d4420',
          950: '#143016',
        },
        'shala-secondary': {
          DEFAULT: '#FF7F11',
          50: '#fff3ea',
          100: '#ffe3c8',
          200: '#ffca92',
          300: '#ffaa51',
          400: '#ff8619',
          500: '#FF7F11',
          600: '#ef6400',
          700: '#c64b02',
          800: '#9d3b0b',
          900: '#7e330d',
        },
        navy: {
          50: '#eef1f6',
          100: '#d5dbe8',
          200: '#adb8d1',
          300: '#8494b9',
          400: '#5c71a2',
          500: '#3a528a',
          600: '#2a3f6e',
          700: '#1c3d7a',
          800: '#132d5e',
          900: '#0a1e3d',
          950: '#0a1128',
        },
        gold: {
          300: '#e0cc6d',
          400: '#d4b94e',
          500: '#c9a840',
          600: '#b08e2a',
          700: '#8a6f1f',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.6s ease-out',
        'slide-up': 'slideUp 0.5s ease-out',
        'float': 'float 6s ease-in-out infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0) rotate(45deg)' },
          '50%': { transform: 'translateY(-20px) rotate(45deg)' },
        },
      },
    },
  },
  plugins: [],
};
