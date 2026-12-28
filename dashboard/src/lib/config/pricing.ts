/**
 * Grille tarifaire par défaut (utilisée seulement pour ce que le back-end ne définit pas).
 * Priorité : GET /public/pricing > ces valeurs, champ par champ (voir lib/server/content.ts).
 * Montants CAD : grille commerciale validée. Autres devises : équivalences à confirmer.
 */
export const DEFAULT_PRICING_GRID = {
	plans: {
		starter: {
			monthly: { CAD: 100, USD: 79, EUR: 69, XOF: 49000, XAF: 49000 },
			annual: { CAD: 1000, USD: 790, EUR: 690, XOF: 490000, XAF: 490000 },
			minimum_commitment: { CAD: 0, USD: 0, EUR: 0, XOF: 0, XAF: 0 }
		},
		business: {
			monthly: { CAD: 300, USD: 239, EUR: 209, XOF: 149000, XAF: 149000 },
			annual: { CAD: 3000, USD: 2390, EUR: 2090, XOF: 1490000, XAF: 1490000 },
			minimum_commitment: { CAD: 0, USD: 0, EUR: 0, XOF: 0, XAF: 0 }
		},
		enterprise: {
			monthly: { CAD: 1000, USD: 799, EUR: 699, XOF: 499000, XAF: 499000 },
			annual: { CAD: 10000, USD: 7990, EUR: 6990, XOF: 4990000, XAF: 4990000 },
			minimum_commitment: { CAD: 0, USD: 0, EUR: 0, XOF: 0, XAF: 0 }
		}
	},
	usage: {
		kyc: { CAD: 1.25, USD: 1.00, EUR: 0.92, XOF: 625, XAF: 625 },
		kyb: { CAD: 8.00, USD: 6.40, EUR: 5.85, XOF: 4000, XAF: 4000 },
		biometrics: { CAD: 0.90, USD: 0.73, EUR: 0.68, XOF: 450, XAF: 450 },
		data_check: { CAD: 0.04, USD: 0.03, EUR: 0.03, XOF: 20, XAF: 20 }
	},
	options: {
		monitoring_monthly: { CAD: 50, USD: 40, EUR: 36, XOF: 24500, XAF: 24500 }
	},
	integration_fee: {
		enabled: false,
		amounts: { CAD: 2500, USD: 2000, EUR: 1800, XOF: 1200000, XAF: 1200000 }
	}
};

export type PriceGrid = typeof DEFAULT_PRICING_GRID;
export type Plan = 'starter' | 'business' | 'enterprise';
export type Service = 'kyc' | 'kyb' | 'biometrics' | 'data_check';

/** Complète la grille du back-end avec les valeurs par défaut : toute valeur définie côté back-end gagne. */
export function withDefaults<T>(remote: unknown, fallback: T): T {
	if (fallback && typeof fallback === 'object') {
		const source = remote && typeof remote === 'object' ? (remote as Record<string, unknown>) : {};
		const merged: Record<string, unknown> = { ...source };
		for (const [k, v] of Object.entries(fallback)) merged[k] = withDefaults(source[k], v);
		return merged as T;
	}
	// Certains back-ends sérialisent les décimaux en texte ("1.25").
	if (typeof fallback === 'number') {
		const n = typeof remote === 'string' && remote.trim() ? Number(remote) : remote;
		return typeof n === 'number' && Number.isFinite(n) ? (n as T) : fallback;
	}
	return typeof remote === typeof fallback ? (remote as T) : fallback;
}

export const PLANS: Plan[] = ['starter', 'business', 'enterprise'];
export const CURRENCIES = ['CAD', 'USD', 'EUR', 'XOF', 'XAF'] as const;
export type Currency = (typeof CURRENCIES)[number];
export type Cycle = 'monthly' | 'annual';
export type Unit = 'kyc' | 'kyb' | 'biometrics' | 'data_check' | 'monitoring';
