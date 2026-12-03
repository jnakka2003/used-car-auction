// Tailwind v3 config. Build with scripts/build_css.ps1 (standalone CLI, no Node).
// Every colour and font is a var() of a token in app/static/src/tokens.css
// (Hallmark Vantage theme, docs/design-system.md). No literal colours here.
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/templates/**/*.html",
    "./app/static/js/**/*.js",
    "./app/**/*.py",
  ],
  theme: {
    extend: {
      colors: {
        paper: "var(--color-paper)",
        "paper-2": "var(--color-paper-2)",
        "paper-3": "var(--color-paper-3)",
        ink: "var(--color-ink)",
        "ink-2": "var(--color-ink-2)",
        muted: "var(--color-muted)",
        rule: "var(--color-rule)",
        "rule-2": "var(--color-rule-2)",
        field: "var(--color-field)",
        accent: "var(--color-accent)",
        "accent-hi": "var(--color-accent-hi)",
        "accent-ink": "var(--color-accent-ink)",
        focus: "var(--color-focus)",
        success: "var(--color-success)",
        "success-soft": "var(--color-success-soft)",
        warning: "var(--color-warning)",
        "warning-soft": "var(--color-warning-soft)",
        danger: "var(--color-error)",
        "danger-soft": "var(--color-error-soft)",
        info: "var(--color-info)",
        "info-soft": "var(--color-info-soft)",
        "on-status": "var(--color-on-status)",
        gray: { 200: "var(--color-rule)", 400: "var(--color-muted)" },
      },
      // Tailwind's own defaults (Preflight borders and placeholders) point at tokens too.
      borderColor: { DEFAULT: "var(--color-rule)" },
      // The spacing steps that match the shared scale resolve to its tokens (same sizes).
      spacing: {
        "0.5": "var(--space-3xs)", "1": "var(--space-2xs)", "2": "var(--space-xs)",
        "3": "var(--space-sm)", "4": "var(--space-md)", "6": "var(--space-lg)",
        "10": "var(--space-xl)", "16": "var(--space-2xl)", "24": "var(--space-3xl)",
      },
      fontFamily: {
        display: "var(--font-display)",
        sans: "var(--font-body)",
      },
      borderRadius: {
        card: "var(--radius-card)",
        pill: "var(--radius-pill)",
      },
      maxWidth: {
        page: "72rem",
      },
    },
  },
  // Focus is an outline from base.css (gate 26a), so the ring utilities and their
  // default variables (a stock blue) are not built.
  corePlugins: { ringWidth: false, ringColor: false, ringOffsetWidth: false, ringOffsetColor: false, ringOpacity: false },
  plugins: [],
};
