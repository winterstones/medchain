/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          slate: '#0f172a', // Slate 900 par défaut de Tailwind
          dark: '#020617',  // Slate 950 pour des contrastes profonds
          neon: '#00f0ff',  // Cyan Neon (Cyber-medical)
          dimmed: '#007a82' // Cyan assombri pour les états inactifs
        }
      },
      boxShadow: {
        // Effet de lueur néon pour les boutons d'action ou les terminaux HUD
        'neon': '0 0 5px theme("colors.brand.neon"), 0 0 20px rgba(0, 240, 255, 0.3)',
        'neon-strong': '0 0 5px theme("colors.brand.neon"), 0 0 20px theme("colors.brand.neon")',
      },
      fontFamily: {
        // Police type terminal/code pour l'aspect industriel
        mono: ['"Fira Code"', '"JetBrains Mono"', 'monospace'], 
      }
    },
  },
  plugins: [],
}