export type Plan = 'starter' | 'business' | 'enterprise';
export type Service = 'kyc' | 'kyb' | 'biometrics' | 'data_check';

export interface PriceGrid {
	plans: Record<Plan, { monthly: Record<string, number>; annual?: Record<string, number>; minimum_commitment?: Record<string, number> }>;
	usage: Record<Service, Record<string, number>>;
	options: { monitoring_monthly: Record<string, number> };
	integration_fee: { enabled: boolean; amounts: Record<string, number> };
}
