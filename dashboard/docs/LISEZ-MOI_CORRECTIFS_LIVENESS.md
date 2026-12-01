# Correctifs : erreur 500, téléphone et QR code, pages Liveness et Biométrie

## Ce qui était cassé et pourquoi

| Problème | Cause | Correctif |
|---|---|---|
| Erreur 500 sur le détail d'un dossier | La table `kyc_liveness_sessions` n'existait pas, car la migration 0004 n'avait pas été appliquée. | L'API crée la table et met à jour les parcours toute seule au démarrage (`bootstrap.py`). La migration 0004 devient idempotente. |
| Le QR code ouvre la page de login | La page caméra se trouvait dans `src/routes/app/liveness/[token]`, et tout ce qui est sous `/app` exige une connexion. | La page est déplacée dans `src/routes/liveness/[token]`, qui est publique. |
| La page caméra plante | `publicBackend` manquait dans `src/lib/server/backend.ts`. | La fonction est ajoutée à votre `backend.ts`. |
| Le téléphone n'ouvre pas le lien | Le lien pointait vers `localhost`. | Le lien reprend l'adresse sous laquelle le dashboard est ouvert, par exemple `https://192.168.1.20:5173`. |
| Le téléphone refuse la caméra | Les navigateurs mobiles exigent https pour la caméra. | `npm run dev -- --host` lance le dashboard en https sur le réseau local. |
| Les pages Liveness et Biométrie sont vides ou fictives | Elles appelaient des endpoints qui n'existaient pas. | Ajout de `GET /liveness/sessions`, `GET /liveness/stats` et `GET /biometrics/sessions`. Les deux pages affichent maintenant les vraies données. |

## 1. Fichiers à SUPPRIMER (dashboard)

```
src/routes/app/liveness/[token]/                 (tout le dossier, remplacé par src/routes/liveness/[token]/)
src/routes/verify/                               (tout le dossier : ancienne maquette)
src/lib/components/biometrics/                   (tout le dossier : ancienne maquette « bientôt »)
src/lib/components/liveness/LinkGenerator.svelte
src/lib/components/liveness/MobileCapture.svelte
src/lib/components/liveness/ThresholdCard.svelte
src/lib/components/liveness/HowItWorks.svelte
```

Ne supprimez **pas** `src/routes/app/liveness/+page.svelte` ni `+page.server.ts` : ils sont remplacés par les
nouvelles versions.

## 2. Fichiers à remplacer ou créer

**Backend** (`backend/`)

```
app/main.py
app/modules/biometrics/liveness/bootstrap.py      (nouveau)
app/modules/biometrics/liveness/routes.py
app/modules/biometrics/liveness/schemas.py
app/modules/biometrics/liveness/service.py
app/shared/image_processing/faces.py
migrations/versions/0004_liveness.py
```

**Dashboard** (`dashboard/`)

```
vite.config.ts
src/lib/server/backend.ts
src/lib/server/endpoints.ts
src/lib/server/liveness.ts                        (nouveau)
src/lib/config/navigation.ts
src/lib/config/modules.ts
src/lib/components/kyc/kycText.ts
src/lib/components/kyc/LivenessPanel.svelte
src/lib/components/liveness/index.ts
src/lib/components/liveness/SessionsBoard.svelte  (nouveau)
src/routes/liveness/[token]/+page.server.ts       (nouveau dossier)
src/routes/liveness/[token]/+page.svelte
src/routes/liveness/[token]/submit/+server.ts
src/routes/app/liveness/+page.server.ts
src/routes/app/liveness/+page.svelte
src/routes/app/biometrics/+page.server.ts
src/routes/app/biometrics/+page.svelte
src/routes/app/verifications/[id]/+page.server.ts
```

`vite.config.ts` : si le vôtre contient d'autres options, gardez-les. Ajoutez seulement l'import `basicSsl` et les
lignes qui utilisent `lan`.

## 3. Installer, puis lancer

```powershell
# dashboard : certificat https auto-signé pour le réseau local
cd dashboard
npm i -D @vitejs/plugin-basic-ssl

# backend : vérifier que les dépendances sont là
cd ../backend
pip install boto3 redis segno
```

Dans `backend/.env`, `FACE_MODELS_DIR` doit pointer vers le dossier qui contient
`face_detection_yunet_2023mar.onnx` et `face_recognition_sface_2021dec.onnx` (par défaut `./var/models`). Au
démarrage, l'API écrit « Modèles de visage chargés » dans les logs. Sinon, elle écrit « Biométrie indisponible »
avec la raison. La page **Liveness** affiche aussi cet état.

```powershell
# terminal 1 : API
cd backend ; uvicorn app.main:app --reload
# terminal 2 : dashboard accessible depuis le téléphone
cd dashboard ; npm run dev -- --host
```

Vite affiche deux adresses : `Local` et `Network`. Repérez celle du réseau, par exemple
`https://192.168.1.20:5173`.

## 4. Tester avec le téléphone

1. Le PC et le téléphone doivent être sur le **même Wi-Fi**. Si Windows le demande, autorisez Node.js sur les
   réseaux privés.
2. Sur le PC, ouvrez le dashboard via l'adresse **réseau** (`https://192.168.1.20:5173`) et non via `localhost`.
   Le navigateur signale un certificat non fiable : cliquez sur *Avancé*, puis *Continuer*. Reconnectez-vous,
   car les cookies sont propres à chaque adresse.
3. Créez une vérification avec « vérification faciale », attendez la fin de l'analyse, puis cliquez
   **Générer le lien**. Le lien et le QR code commencent par `https://192.168.1.20:5173/liveness/izl_…`.
4. Scannez le QR code avec le téléphone, acceptez l'avertissement du certificat, puis touchez « Activer la
   caméra ». Suivez les étapes : de face, puis gauche et droite.
5. Le dossier se met à jour tout seul : photo du document et selfie côte à côte, similarité, résultat. Les pages
   **Liveness** et **Biométrie** listent la session.

Si le panneau affiche « Ce lien pointe vers localhost », c'est que le dashboard a été ouvert via `localhost`.
Rouvrez-le avec l'adresse réseau et régénérez le lien. La webcam du PC, elle, fonctionne déjà sur `localhost`.

**Variante tunnel** (téléphone en 4G, hors du Wi-Fi) : lancez `cloudflared tunnel --url http://localhost:5173`
et mettez l'URL obtenue dans `LIVENESS_BASE_URL=https://xxxx.trycloudflare.com/liveness` (backend/.env).
Ajoutez aussi `server: { allowedHosts: true }` dans `vite.config.ts`.

**Production** : `LIVENESS_BASE_URL=https://<votre-domaine>/liveness`, et le domaine du dashboard dans
`FRONTEND_URL` ou `CORS_ORIGINS`. En production, une adresse de lien non déclarée est refusée. Avec
adapter-node, mettez `BODY_SIZE_LIMIT=5M`, car les trois captures pèsent environ 0,5 Mo.

## 5. Nouveaux endpoints

| Route | Rôle |
|---|---|
| `POST /kyc/cases/{id}/liveness` | `{email?, language?, base_url?}` → lien, QR code SVG, expiration, défi |
| `GET /kyc/cases/{id}/liveness` | Sessions du dossier |
| `GET /liveness/sessions?status=&search=&page=&page_size=` | Toutes les sessions de l'organisation |
| `GET /liveness/stats` | Compteurs par statut, seuil, moteur, `models_ready` |
| `GET /biometrics/sessions?status=passed\|review\|failed` | Comparaisons faciales terminées |
| `GET /liveness/session` | Public, en-tête `X-Liveness-Token` |
| `POST /liveness/session/frames` | Public, multipart `frames` × 3 |

## 6. Rappel

- Le bouton « Générer le lien » n'apparaît que si le module **liveness** est activé pour l'organisation
  (Admin → Tenants). Le menu Biométrie suit ce même module.
- `alembic upgrade head` reste conseillé, mais n'est plus obligatoire pour que tout fonctionne.
