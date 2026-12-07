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
	adminMembers: 'live',
	adminKyc: 'live',
	adminKyb: 'live',
	adminLiveness: 'live',
	adminPricing: 'live',
	adminDevelopers: 'live',
	adminAudit: 'live',
	adminSystem: 'live',
	adminAnnouncements: 'soon',
	adminNotifications: 'soon'
} as const satisfies Record<string, Availability>;

export type FeatureKey = keyof typeof FEATURES;

export const isLive = (key?: FeatureKey): boolean => !key || FEATURES[key] === 'live';
export const isHidden = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'hidden';
export const isSoon = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'soon';
