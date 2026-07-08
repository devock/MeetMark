/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{html,js}"],
  theme: {
    extend: {
      colors: {
        canvas: "#f4f2f8",   // fond général
        ink:    "#1c1a26",   // texte principal / base des bordures (via ink/10)
        night:  "#2a2735",   // texte de contenu
        dusk:   "#4a4558",   // texte secondaire foncé
        fog:    "#6b6578",   // texte de statut
        mist:   "#8b8698",   // sous-titres / icônes inactives
        haze:   "#a8a3b8",   // placeholders / texte discret
        pale:   "#c9c5d6",   // pastille inactive
        lav:    "#7c6bff",   // violet accent
        rose:   "#ff6b9d",   // rose accent
      },
    },
  },
  plugins: [],
};
