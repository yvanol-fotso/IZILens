# IZI LENS : Dashboard

SvelteKit 2, Svelte 5, TypeScript, SCSS, adaptateur Node. Interface FR/EN.

## Démarrage

```bash
cd dashboard
npm install
cp .env.example .env        # BACKEND_SERVICE_URL, GOOGLE_* si besoin
npm run dev                 # http://localhost:5173
npm run check && npm run build
```

## Organisation

- `src/routes/(marketing)` : site public.
- `src/routes/app` : espace client ; `app/admin` : back-office Kafintech.
- `src/lib/components` : composants par domaine ; `shared/` pour les réutilisables.
- `src/lib/server` : appels backend, proxy et authentification.
- `src/lib/i18n` : traductions ; `src/content` : pages légales.

## Sessions

- Connexion par e-mail ou Google, jetons en cookies `httpOnly`.
- Déconnexion après 30 minutes d'inactivité.

## Résultats KYC

Le client voit les données lues, la photo recadrée, la capture du liveness et les documents déposés. Vidéo : 5 Mo maximum.

## Production

Définir `ORIGIN` (URL publique exacte), `BACKEND_SERVICE_URL` et `BODY_SIZE_LIMIT` (20M minimum).
