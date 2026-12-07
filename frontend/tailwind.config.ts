import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        pp: {
          bg: "#FFFFFF",
          surface: "#FFF7FA",
          baby: "#FFF0F5",
          soft: "#F8C8DC",
          primary: "#D978A4",
          hover: "#C65F91",
          text: "#302632",
          muted: "#887985",
          border: "#F1E2E9",
        },
      },
    },
  },
  plugins: [],
};

export default config;
