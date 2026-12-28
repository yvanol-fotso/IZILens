import { toastSuccess } from '$lib/stores/toast';

export function copy(node: HTMLElement, params: { text: string; message?: string }) {
	let current = params;
	const handler = async () => {
		try {
			await navigator.clipboard.writeText(current.text);
			toastSuccess(current.message ?? 'Copié');
		} catch {
		}
	};
	node.addEventListener('click', handler);
	return {
		update(next: { text: string; message?: string }) {
			current = next;
		},
		destroy() {
			node.removeEventListener('click', handler);
		}
	};
}
