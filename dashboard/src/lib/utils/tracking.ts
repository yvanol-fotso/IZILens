import { get } from 'svelte/store';
import { consent, type OptionalCategory } from '$lib/stores/consent';

export function onConsent(category: OptionalCategory, load: () => void) {
	let done = false;
	const run = () => {
		if (!done && get(consent).choices[category]) {
			done = true;
			load();
		}
	};
	run();
	const handler = () => run();
	window.addEventListener('izi:consent', handler);
	return () => window.removeEventListener('izi:consent', handler);
}
