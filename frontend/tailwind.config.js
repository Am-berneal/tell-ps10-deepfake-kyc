/**
 * Ported directly from the Stitch design system export
 * (tell_design_system.md) rather than re-derived, so the React build and
 * the original Stitch screens stay pixel-aligned.
 */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "navy-background": "#0B1220",
        "slate-panel": "#151D2B",
        "cyan-accent": "#38E8E0",
        "on-cyan-accent": "#003735",
        surface: "#0B1220",
        "surface-container-lowest": "#060E1C",
        "surface-container-low": "#101827",
        "surface-container": "#151D2B",
        "surface-container-high": "#1E2738",
        "surface-container-highest": "#273245",
        "on-surface": "#F1F5F9",
        "on-surface-variant": "#94A3B8",
        "on-surface-muted": "#64748B",
        primary: "#38E8E0",
        "on-primary": "#003735",
        "primary-container": "#0E333A",
        "on-primary-container": "#99FFF8",
        secondary: "#9AD1CC",
        "on-secondary": "#003735",
        outline: "#475569",
        "outline-variant": "#263144",
        error: "#FFB4AB",
        "on-error": "#690005",
        success: "#34D399",
        "on-success": "#022C22",
        warning: "#FBBF24",
        "on-warning": "#451A03",
      },
      borderRadius: {
        sm: "6px",
        DEFAULT: "8px",
        md: "12px",
        lg: "16px",
        full: "9999px",
      },
      spacing: {
        "gutter-xs": "4px",
        "gutter-sm": "8px",
        "gutter-md": "12px",
        "gutter-lg": "16px",
        "gutter-xl": "24px",
        section: "32px",
        "sidebar-width": "240px",
      },
      fontFamily: {
        display: ['"Inter"', "sans-serif"],
        headline: ['"Inter"', "sans-serif"],
        title: ['"Inter"', "sans-serif"],
        body: ['"Inter"', "sans-serif"],
        label: ['"Inter"', "sans-serif"],
        mono: ['"Source Code Pro"', "monospace"],
      },
    },
  },
  plugins: [],
};
