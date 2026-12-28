import { toast } from '$lib/stores/toast';

/** Message de fin de vérification faciale (retour de la capture, ou résultat reçu depuis un téléphone). */
export function faceToast(status: string, locale: string, path: string) {
	const en = locale === 'en';
	if (status === 'failed') {
		toast(en ? 'The face check did not succeed. You can try again.' : 'La vérification faciale n’a pas abouti. Vous pouvez réessayer.', 'error', 8000);
	} else if (path.startsWith('/app/api-keys')) {
		toast(en ? 'Done. A Kafintech administrator will process your file before step 3.' : 'C’est fait. L’administration Kafintech va traiter votre dossier avant l’étape 3.', 'success', 8000);
	} else {
		toast(en ? 'Done: your face check has been submitted.' : 'C’est fait : la vérification faciale a été transmise.', 'success', 8000);
	}
}
