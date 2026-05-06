import type { Config } from "tailwindcss";

/**
 * Tailwind config — extended with the Figma "Trial Design System Experimental"
 * tokens (file BW8a1UT5quooZ5tQYdsPsC). Existing shadcn HSL channels remain
 * in place so primitives keep working; new Figma-named utilities (bg-brand,
 * text-heading, rounded-base, shadow-xs, etc.) are mapped on top.
 */
const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    container: {
      center: true,
      padding: {
        DEFAULT: "1rem",      // 16px on mobile
        sm: "1.5rem",         // 24px on small
        lg: "2rem",           // 32px on large+
      },
      screens: {
        sm: "640px",
        md: "768px",
        lg: "1024px",
        xl: "1280px",
        "2xl": "1440px",      // tighter so 1440 desktops aren't sparse
      },
    },
    extend: {
      colors: {
        // shadcn HSL surfaces
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
          // Figma primary scale (#1447e6 = 700)
          50: "var(--color-primary-50)",
          100: "var(--color-primary-100)",
          200: "var(--color-primary-200)",
          300: "var(--color-primary-300)",
          400: "var(--color-primary-400)",
          500: "var(--color-primary-500)",
          600: "var(--color-primary-600)",
          700: "var(--color-primary-700)",
          800: "var(--color-primary-800)",
          900: "var(--color-primary-900)",
          950: "var(--color-primary-950)",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        success: "hsl(var(--success))",
        warning: "hsl(var(--warning))",

        // Figma-named semantic tokens — these let JSX use bg-brand, text-heading…
        brand: {
          DEFAULT: "var(--color-bg-brand)",
          strong: "var(--color-bg-brand-strong)",
          soft: "var(--color-bg-brand-soft)",
          softer: "var(--color-bg-brand-softer)",
        },
        heading: "var(--color-text-heading)",
        body: "var(--color-text-body)",
        "body-subtle": "var(--color-text-body-subtle)",
        "fg-brand": "var(--color-text-fg-brand)",
        "fg-brand-strong": "var(--color-text-fg-brand-strong)",
        "fg-warning": "var(--color-text-fg-warning)",
        "fg-danger": "var(--color-text-fg-danger)",
        "border-default": "var(--color-border-default)",
        "border-brand": "var(--color-border-brand)",
        "border-brand-subtle": "var(--color-border-brand-subtle)",
        "bg-secondary-medium": "var(--color-bg-secondary-medium)",
        "bg-neutral-tertiary": "var(--color-bg-neutral-tertiary)",
        "bg-warning-soft": "var(--color-bg-warning-soft)",

        // Warm gray neutral (kept for legacy components)
        stone: {
          50: "#FAFAF9", 100: "#F5F5F4", 200: "#E7E5E4", 300: "#D6D3D1",
          400: "#A8A29E", 500: "#78716C", 600: "#57534E", 700: "#44403C",
          800: "#292524", 900: "#1C1917", 950: "#0C0A09",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["var(--font-inter)", "ui-sans-serif", "system-ui"],
        mono: ["var(--font-jetbrains)", "ui-monospace", "JetBrains Mono", "SF Mono", "Menlo", "monospace"],
      },
      // Figma type ramp — paired sizes with line-heights
      fontSize: {
        xs: ["12px", { lineHeight: "16px" }],
        sm: ["14px", { lineHeight: "20px" }],
        base: ["16px", { lineHeight: "24px" }],
        lg: ["18px", { lineHeight: "28px" }],
        xl: ["20px", { lineHeight: "28px" }],
        "2xl": ["24px", { lineHeight: "32px" }],
        "3xl": ["30px", { lineHeight: "36px" }],
        "4xl": ["36px", { lineHeight: "40px", letterSpacing: "-0.025em" }],
        "5xl": ["48px", { lineHeight: "1.05", letterSpacing: "-0.03em" }],
        "6xl": ["60px", { lineHeight: "1.0", letterSpacing: "-0.035em" }],
      },
      lineHeight: {
        4: "16px",
        5: "20px",
        6: "24px",
        7: "28px",
        8: "32px",
        9: "36px",
      },
      spacing: {
        // Half-step Figma spacing additions on top of Tailwind defaults
        0.5: "2px",
        1.5: "6px",
        2.5: "10px",
        3.5: "14px",
        4.5: "18px",
      },
      borderRadius: {
        none: "0",
        xs: "4px",
        sm: "6px",
        md: "8px",
        // Figma rounded-base — primary product radius (12px)
        base: "12px",
        lg: "var(--radius)",
        xl: "calc(var(--radius) + 4px)",
        "2xl": "calc(var(--radius) + 10px)",
        "3xl": "calc(var(--radius) + 16px)",
        full: "9999px",
      },
      boxShadow: {
        // Figma-sourced
        xs: "var(--shadow-figma-xs)",
        sm: "var(--shadow-figma-sm)",
        DEFAULT: "var(--shadow-figma-sm)",
        md: "var(--shadow-figma-md)",
        // Project shadows (kept)
        soft: "0 1px 2px 0 rgb(0 0 0 / 0.04), 0 1px 3px 0 rgb(0 0 0 / 0.06)",
        elevated: "0 4px 16px -2px rgb(0 0 0 / 0.06), 0 2px 6px -1px rgb(0 0 0 / 0.04)",
        floating: "0 12px 36px -12px rgb(0 0 0 / 0.18), 0 4px 12px -4px rgb(0 0 0 / 0.08)",
        glow: "0 0 0 1px hsl(var(--primary) / 0.18), 0 8px 24px -8px hsl(var(--primary) / 0.45)",
      },
      letterSpacing: {
        tightest: "-0.04em",
        "extra-tight": "-0.025em",
        tight: "-0.025em",
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
        "fade-in": {
          from: { opacity: "0", transform: "translateY(4px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        flow: {
          "0%": { strokeDashoffset: "120" },
          "100%": { strokeDashoffset: "0" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
        "fade-in": "fade-in 0.4s cubic-bezier(0.22, 1, 0.36, 1)",
        shimmer: "shimmer 2.4s linear infinite",
        flow: "flow 1.6s ease-in-out infinite",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};

export default config;
