/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0b1220",
        panel: "#111a2c",
        edge: "#1e293b",
        accent: "#22d3ee",
      },
    },
  },
  plugins: [],
}