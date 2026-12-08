import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./features/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070d19",
          900: "#0b1324",
          800: "#121f38",
          700: "#1a2b4c",
        },
        accent: {
          green: "#10b981",
          "green-bright": "#22c55e",
          orange: "#f97316",
        },
      },
    },
  },
  plugins: [],
};

export default config;
