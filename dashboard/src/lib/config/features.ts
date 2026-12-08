/**
 * ╔═══════════════════════════════════════════════════════════════════════════════╗
 * ║  INTERRUPTEUR DES FONCTIONNALITÉS : le SEUL fichier à modifier pour ouvrir     ║
 * ║  une fonctionnalité « Bientôt ».                                               ║
 * ╚═══════════════════════════════════════════════════════════════════════════════╝
 *
 *   'live' → fonctionnalité ouverte : menu cliquable, page accessible.
 *   'hidden' → fonctionnalité développée mais ABSENTE du menu (adresse directe redirigée).
 *            Passez à 'live' pour la faire réapparaître, cliquable.
 *   'soon' → fonctionnalité développée mais VERROUILLÉE : badge « Bientôt », clic bloqué,
 *            et l'accès direct par l'adresse redirige vers le tableau de bord.
 *
 * Pour activer une fonctionnalité après accord commercial : passez simplement sa valeur à 'live'.
 */
export type Availability = 'live' | 'soon' | 'hidden';

export const FEATURES = {
	// ── Espace client ────────────────────────────────────────────────────────
	overview: 'live',
	verifications: 'live', // KYC
	kyb: 'live',
	liveness: 'live', // intégré au parcours de vérification (plus d'entrée de menu)
	apiKeys: 'live',
	developers: 'live',
	settings: 'live',
	billing: 'live',
	team: 'hidden', // Équipe : fonctionnalité prête, masquée → 'live' pour l'afficher
	audit: 'hidden', // Journal d'audit : idem
	biometrics: 'soon', // empreinte digitale
	aml: 'soon',

	// ── Espace d'administration Kafintech ────────────────────────────────────
	adminSummary: 'live',
	adminOrganizations: 'live',
	adminVerifications: 'live', // identités des organisations clientes (passage en Live)
	adminSubscriptions: 'live',
	adminDevelopers: 'live',
	adminMembers: 'live',
	adminPricing: 'hidden', // éditeur des forfaits (site + facturation) : prêt, masqué → 'live' pour l'afficher
	adminLegal: 'hidden', // éditeur Conditions / Confidentialité / Cookies, versions conservées : idem
	adminAudit: 'hidden', // journal d'audit : idem
	adminSystem: 'live'
} as const satisfies Record<string, Availability>;

export type FeatureKey = keyof typeof FEATURES;

export const isLive = (key?: FeatureKey): boolean => !key || FEATURES[key] === 'live';
export const isHidden = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'hidden';
export const isSoon = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'soon';
