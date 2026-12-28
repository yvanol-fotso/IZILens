import type { Currency, PriceGrid as Grid, Unit } from '$lib/config/pricing';
export type Plan = 'starter' | 'business' | 'enterprise';
export type Service = 'kyc' | 'kyb' | 'biometrics' | 'data_check';

export interface PriceGrid {
	plans: Record<Plan, { monthly: Record<string, number>; annual?: Record<string, number>; minimum_commitment?: Record<string, number> }>;
	usage: Record<Service, Record<string, number>>;
	options: { monitoring_monthly: Record<string, number> };
	integration_fee: { enabled: boolean; amounts: Record<string, number> };
}

/** Affichage d'un prix, identique sur le site et dans l'application. */
export function formatPrice(v: number, currency: string, locale: string): string {
	const digits = Number.isInteger(v) ? 0 : 2;
	return new Intl.NumberFormat(locale === 'fr' ? 'fr-CA' : 'en-CA', { style: 'currency', currency, currencyDisplay: 'code', minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
}

export const unitPrice = (grid: Grid, unit: Unit, currency: Currency): number =>
	unit === 'monitoring' ? grid.options.monitoring_monthly[currency] : grid.usage[unit][currency];
