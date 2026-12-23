/**
 * Liens des réseaux sociaux : coller l'adresse entre les guillemets.
 * L'icône est toujours affichée ; elle devient cliquable dès que l'adresse est renseignée.
 */
export const SOCIAL_LINKS = {
	linkedin: '',
	facebook: '',
	instagram: '',
	x: ''
};

/** Coordonnées publiques. Contact : aucun téléphone ni adresse détaillée publics (décision validée). */
export const SITE = {
	name: 'IZI LENS',
	company: 'Kafintech Group',
	email: 'contact@izilens.com',
	social: [
		{ id: 'linkedin', label: 'LinkedIn', url: SOCIAL_LINKS.linkedin },
		{ id: 'facebook', label: 'Facebook', url: SOCIAL_LINKS.facebook },
		{ id: 'instagram', label: 'Instagram', url: SOCIAL_LINKS.instagram },
		{ id: 'x', label: 'X (Twitter)', url: SOCIAL_LINKS.x }
	]
};
