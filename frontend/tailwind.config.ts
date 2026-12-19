import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef3fb",
          100: "#d6e1f5",
          200: "#adc3eb",
          300: "#7c9ddb",
          400: "#4f76c6",
          500: "#2f57aa",
          600: "#22448d",
          700: "#1b3772",
          800: "#152b5c",
          900: "#0f2148",
          950: "#091531",
        },
      },
      fontFamily: {
        sans: ['"Segoe UI"', "system-ui", "-apple-system", "Roboto", "Arial", "sans-serif"],
      },
    },
  },
  plugins: [],
} satisfies Config;
