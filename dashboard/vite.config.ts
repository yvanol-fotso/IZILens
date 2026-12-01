import { sveltekit } from '@sveltejs/kit/vite';
import basicSsl from '@vitejs/plugin-basic-ssl';
import { defineConfig } from 'vite';

/**
 * `npm run dev`            → http://localhost:5173 (comme avant ; la webcam du PC fonctionne sur localhost)
 * `npm run dev -- --host`  → https://<IP-du-PC>:5173 sur tout le réseau local, avec un certificat auto-signé,
 *                            pour que le téléphone puisse ouvrir le lien du QR code ET activer la caméra
 *                            (les navigateurs mobiles exigent https pour la caméra).
 */
const lan = process.argv.includes('--host');

export default defineConfig({
	plugins: [sveltekit(), ...(lan ? [basicSsl()] : [])],
	server: lan ? { host: true, port: 5173 } : undefined
});
