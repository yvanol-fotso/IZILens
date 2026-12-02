/**
 * ╔═══════════════════════════════════════════════════════════════════════════════╗
 * ║  INTERRUPTEUR DES FONCTIONNALITÉS : le SEUL fichier à modifier pour ouvrir     ║
 * ║  une fonctionnalité « Bientôt ».                                               ║
 * ╚═══════════════════════════════════════════════════════════════════════════════╝
 *
 *   'live' → fonctionnalité ouverte : menu cliquable, page accessible.
 *   'soon' → fonctionnalité développée mais VERROUILLÉE : badge « Bientôt », clic bloqué,
 *            et l'accès direct par l'adresse redirige vers le tableau de bord.
 *
 * Pour activer une fonctionnalité après accord commercial : passez simplement sa valeur à 'live'.
 */
export type Availability = 'live' | 'soon';

export const FEATURES = {
	// ── Espace client ────────────────────────────────────────────────────────
	overview: 'live',
	verifications: 'live', // KYC
	kyb: 'live',
	liveness: 'live', // Liveness & détection faciale
	apiKeys: 'live',
	developers: 'live',
	settings: 'live',
	billing: 'live',
	analytics: 'soon',
	team: 'soon',
	audit: 'soon',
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
export const isSoon = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'soon';
