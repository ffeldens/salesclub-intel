/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        sc: {
          red: '#AF0002',
          'red-logo': '#FA0100',
          'red-hover': '#BF2C2D',
          black: '#0C0C0C',
          'black-card': '#121316',
          'gray-dark': '#1F2124',
          gray: '#54595F',
          white: '#FAFAFA',
          wine: '#350001',
          teal: '#6AD1D2',
        },
      },
      fontFamily: {
        heebo: ['Heebo', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
