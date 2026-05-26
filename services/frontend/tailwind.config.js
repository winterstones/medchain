/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        rhine: {
          bg: '#F0EDE8',        // Fond principal warm off-white
          surface: '#FAFAF8',   // Panneaux / cartes
          panel: '#E8E4DE',     // Bordures panneaux
          border: '#D4D0CA',    // Bordures subtiles
          accent: '#E8961E',    // Orange Rhine Lab
          'accent-dark': '#C47A0E',
          'accent-light': '#F5B04D',
          charcoal: '#2D2D2D',  // Texte principal
          steel: '#6B7280',     // Texte secondaire
          muted: '#9CA3AF',     // Texte désactivé
          dark: '#1A1A1E',      // Footer / barre sombre
          'dark-surface': '#2A2A2E',
          success: '#22C55E',
          danger: '#EF4444',
          info: '#3B82F6',
        }
      },
      boxShadow: {
        'rhine': '0 1px 3px rgba(0,0,0,0.06), 0 4px 12px rgba(0,0,0,0.04)',
        'rhine-md': '0 2px 8px rgba(0,0,0,0.08), 0 8px 24px rgba(0,0,0,0.06)',
        'rhine-accent': '0 0 0 1px rgba(232,150,30,0.3), 0 4px 12px rgba(232,150,30,0.15)',
        'rhine-inset': 'inset 0 1px 2px rgba(0,0,0,0.06)',
      },
      fontFamily: {
        sans: ['"Inter"', '"Noto Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
        display: ['"Outfit"', '"Inter"', 'system-ui', 'sans-serif'],
      },
      animation: {
        'scan-line': 'scanLine 3s ease-in-out infinite',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'slide-up': 'slideUp 0.4s ease-out',
      },
      keyframes: {
        scanLine: {
          '0%, 100%': { transform: 'translateY(0%)' },
          '50%': { transform: 'translateY(100%)' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(12px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        }
      }
    },
  },
  plugins: [],
}