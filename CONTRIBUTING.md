# Contributing to MeetMark

*(version française plus bas)*

Thanks for your interest in MeetMark! Contributions of all kinds are welcome: bug reports, feature requests, documentation, translations and code.

## Getting started

1. Fork and clone the repository.
2. Install the backend dependencies: `python -m pip install -r backend/requirements.txt` (plus `backend/requirements-dev.txt` for tests/lint).
3. Install the frontend dependencies: `cd frontend && npm install && npm run build:css`.
4. Run the app: `npm start` from `frontend/` (it spawns the Python backend itself).

## Development guidelines

- **Backend**: Python 3.11+ (FastAPI). Lint with `ruff check backend`.
- **Frontend**: Electron + vanilla JS + Tailwind. Lint with `npx eslint .` from `frontend/`. Recompile CSS after changing classes: `npm run build:css`.
- **Tests**: `python -m pytest backend/tests` — please add tests for new backend logic.
- Keep the UI translatable: user-facing strings go through the i18n dictionaries (`frontend/src/i18n.js`, `backend/src/i18n.py`).

## Submitting changes

1. Create a branch from `develop`.
2. Make your changes with clear commits.
3. Make sure `ruff`, `eslint` and `pytest` pass.
4. Open a pull request describing the problem and the solution.

## Reporting bugs

Open an issue with your OS, the app version, steps to reproduce and any relevant logs (the backend logs to the terminal / DevTools console).

---

# Contribuer à MeetMark

Merci de votre intérêt pour MeetMark ! Toutes les contributions sont les bienvenues : rapports de bugs, idées de fonctionnalités, documentation, traductions et code.

## Démarrage

1. Forkez et clonez le dépôt.
2. Installez les dépendances backend : `python -m pip install -r backend/requirements.txt` (plus `backend/requirements-dev.txt` pour les tests et le lint).
3. Installez les dépendances frontend : `cd frontend && npm install && npm run build:css`.
4. Lancez l'application : `npm start` depuis `frontend/` (le backend Python est lancé automatiquement).

## Règles de développement

- **Backend** : Python 3.11+ (FastAPI). Lint : `ruff check backend`.
- **Frontend** : Electron + JS vanilla + Tailwind. Lint : `npx eslint .` depuis `frontend/`. Recompilez le CSS après toute modification de classes : `npm run build:css`.
- **Tests** : `python -m pytest backend/tests` — merci d'ajouter des tests pour toute nouvelle logique backend.
- Gardez l'interface traduisible : les chaînes visibles passent par les dictionnaires i18n (`frontend/src/i18n.js`, `backend/src/i18n.py`).

## Proposer une modification

1. Créez une branche depuis `develop`.
2. Faites des commits clairs.
3. Vérifiez que `ruff`, `eslint` et `pytest` passent.
4. Ouvrez une pull request décrivant le problème et la solution.

## Signaler un bug

Ouvrez une issue en précisant votre OS, la version de l'application, les étapes de reproduction et les logs utiles (le backend logge dans le terminal / la console DevTools).
