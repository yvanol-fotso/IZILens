// live: active | soon: visible, click blocked | hidden: not shown
export type Availability = 'live' | 'soon' | 'hidden';

export const FEATURES = {
	overview: 'live',
	verifications: 'live',
	kyb: 'live',
	liveness: 'live',
	apiKeys: 'live',
	developers: 'live',
	settings: 'live',
	billing: 'live',
	team: 'hidden',
	audit: 'hidden',
	biometrics: 'soon',
	aml: 'soon',

	adminSummary: 'live',
	adminOrganizations: 'live',
	adminVerifications: 'live',
	adminSubscriptions: 'live',
	adminDevelopers: 'live',
	adminMembers: 'live',
	adminPricing: 'hidden',
	adminLegal: 'hidden',
	adminAudit: 'hidden',
	adminSystem: 'live'
} as const satisfies Record<string, Availability>;

export type FeatureKey = keyof typeof FEATURES;

export const isLive = (key?: FeatureKey): boolean => !key || FEATURES[key] === 'live';
export const isHidden = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'hidden';
export const isSoon = (key?: FeatureKey): boolean => !!key && FEATURES[key] === 'soon';
