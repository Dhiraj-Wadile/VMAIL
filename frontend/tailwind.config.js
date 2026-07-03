/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        vmail: {
          50: '#f0f7ff',
          100: '#e0effe',
          200: '#bae0fd',
          300: '#7cc8fb',
          400: '#36aaf5',
          500: '#0c8ee7',
          600: '#0070c4',
          700: '#01599f',
          800: '#064c83',
          900: '#0b406d',
          950: '#072849',
        },
      },
      fontSize: {
        'accessible-base': ['1.125rem', { lineHeight: '1.75' }],
        'accessible-lg': ['1.25rem', { lineHeight: '1.75' }],
        'accessible-xl': ['1.5rem', { lineHeight: '2' }],
      },
      spacing: {
        '18': '4.5rem',
        '22': '5.5rem',
      },
    },
  },
  plugins: [],
}
