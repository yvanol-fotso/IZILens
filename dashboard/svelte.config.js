import adapterNode from '@sveltejs/adapter-node';
import adapterVercel from '@sveltejs/adapter-vercel';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

// Vercel définit la variable VERCEL ; ailleurs (VPS, Docker) on produit le serveur Node lancé par `node build`.
const adapter = process.env.VERCEL ? adapterVercel : adapterNode;

/** @type {import('@sveltejs/kit').Config} */
const config = {
	preprocess: vitePreprocess(),
	kit: { adapter: adapter() }
};

export default config;
