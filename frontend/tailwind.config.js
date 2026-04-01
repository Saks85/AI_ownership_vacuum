/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        heading: ["Merriweather", "serif"],
        body: ["IBM Plex Sans", "sans-serif"]
      },
      colors: {
        vault: {
          ink: "#0f1724",
          mist: "#eaf0f8",
          cobalt: "#1f4d8f",
          brass: "#c49b48",
          ember: "#a6492f"
        }
      },
      boxShadow: {
        ledger: "0 10px 30px rgba(15, 23, 36, 0.12)"
      }
    }
  },
  plugins: []
};
