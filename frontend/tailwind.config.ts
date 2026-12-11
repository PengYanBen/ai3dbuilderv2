import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#0e1116",
        panel: "#151a22",
        edge: "#232a36",
        accent: "#4f8cff",
      },
    },
  },
  plugins: [],
};
export default config;
