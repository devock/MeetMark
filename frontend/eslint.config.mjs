import js from "@eslint/js";
import globals from "globals";

export default [
  {
    ignores: ["node_modules/**", "dist/**", "src/styles/**"],
  },
  {
    files: ["main.js", "preload.js"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "commonjs",
      globals: { ...globals.node },
    },
    rules: {
      ...js.configs.recommended.rules,
      "no-unused-vars": ["error", { argsIgnorePattern: "^_", caughtErrors: "none" }],
      "no-empty": ["error", { allowEmptyCatch: true }],
    },
  },
  {
    files: ["src/**/*.js"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "script",
      globals: {
        ...globals.browser,
        // Exposé par preload.js
        meetmark: "readonly",
        // Définis dans i18n.js, utilisés par renderer.js (scripts globaux)
        I18N: "writable",
        t: "writable",
        applyI18n: "writable",
        currentLang: "writable",
      },
    },
    rules: {
      ...js.configs.recommended.rules,
      "no-unused-vars": ["error", { argsIgnorePattern: "^_", caughtErrors: "none", varsIgnorePattern: "^(I18N|t|applyI18n|currentLang)$" }],
      "no-empty": ["error", { allowEmptyCatch: true }],
    },
  },
  {
    // i18n.js définit les globales déclarées ci-dessus
    files: ["src/i18n.js"],
    rules: {
      "no-redeclare": "off",
    },
  },
];
