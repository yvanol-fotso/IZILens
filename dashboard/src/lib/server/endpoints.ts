export const EP = {
	auth: {
		login: '/auth/login',
		register: '/auth/register',
		refresh: '/auth/refresh',
		logout: '/auth/logout',
		me: '/auth/me',
		changePassword: '/auth/change-password',
		oauth: (provider: string) => `/auth/oauth/${provider}`
	},
	org: {
		me: '/organizations/me',
		list: '/organizations',
		one: (id: string) => `/organizations/${id}`
	},
	users: {
		me: '/users/me'
	},
	apiKeys: {
		list: '/api-keys',
		overview: '/api-keys/overview',
		rotate: (env: string) => `/api-keys/${env}/rotate`,
		one: (id: string) => `/api-keys/${id}`
	},
	kyc: {
		cases: '/kyc/cases',
		one: (id: string) => `/kyc/cases/${id}`,
		result: (id: string) => `/kyc/cases/${id}/result`,
		content: (id: string, docId: string) => `/kyc/cases/${id}/documents/${docId}/content`
	},
	liveness: {
		sessions: '/liveness/sessions',
		stats: '/liveness/stats',
		start: (caseId: string) => `/kyc/cases/${caseId}/liveness`,
		video: (caseId: string) => `/kyc/cases/${caseId}/liveness/video`,
		caseSessions: (caseId: string) => `/kyc/cases/${caseId}/liveness`
	},
	biometrics: {
		sessions: '/biometrics/sessions'
	},
	kyb: {
		cases: '/kyb/cases',
		stats: '/kyb/stats',
		one: (id: string) => `/kyb/cases/${id}`,
		documents: (id: string) => `/kyb/cases/${id}/documents`,
		content: (id: string, docId: string) => `/kyb/cases/${id}/documents/${docId}/content`,
		reanalyze: (id: string) => `/kyb/cases/${id}/reanalyze`
	},
	webhooks: { list: '/webhooks', one: (id: string) => `/webhooks/${id}`, deliveries: (id: string) => `/webhooks/${id}/deliveries` },
	admin: {
		summary: '/admin/summary',
		verifications: '/admin/verifications',
		kycOne: (id: string) => `/admin/kyc/cases/${id}`,
		kycDecision: (id: string) => `/admin/kyc/cases/${id}/decision`,
		kycRequestAction: (id: string) => `/admin/kyc/cases/${id}/request-action`,
		organizations: '/admin/organizations',
		organization: (id: string) => `/admin/organizations/${id}`,
		suspend: (id: string) => `/admin/organizations/${id}/suspend`,
		reactivate: (id: string) => `/admin/organizations/${id}/reactivate`,
		contentPricing: '/admin/content/pricing',
		contentPricingHistory: '/admin/content/pricing/history',
		contentLegal: '/admin/content/legal',
		contentLegalVersion: (id: string) => `/admin/content/legal/versions/${id}`,
		contentLegalRestore: (id: string) => `/admin/content/legal/versions/${id}/restore`,
		cms: '/admin/cms',
		cmsOne: (id: string) => `/admin/cms/${id}`,
		cmsPublish: (id: string) => `/admin/cms/${id}/publish`,
		cmsUnpublish: (id: string) => `/admin/cms/${id}/unpublish`,
		publicRequests: '/admin/public-requests',
		publicRequest: (id: string) => `/admin/public-requests/${id}`,
		publicRequestStatus: (id: string) => `/admin/public-requests/${id}/status`,
		publicRequestNotes: (id: string) => `/admin/public-requests/${id}/notes`,
		members: '/admin/members',
		subscriptions: '/admin/subscriptions',
		developersUsage: '/admin/developers/usage',
		accessRequests: '/admin/developers/access-requests',
	},
	public: { contact: '/public/contact-requests' },
	health: '/health'
} as const;

export const EPX: any = {
	admin: {
		dashboard: '/admin/dashboard',
		infra: '/admin/infrastructure',
		kycCases: '/admin/kyc/cases',
		kycOne: (id: string) => `/admin/kyc/cases/${id}`,
		kycDecision: (id: string) => `/admin/kyc/cases/${id}/decision`,
		pricing: '/admin/billing/pricing',
		pricingHistory: '/admin/billing/pricing/history',
		roles: '/admin/roles',
		security: '/admin/security',
		securitySessions: '/admin/security/sessions',
		securityEvents: '/admin/security/events',
		staff: '/admin/staff',
		audit: '/admin/audit-logs',
		settings: '/admin/settings',
		platform: '/admin/platform/settings',
		providers: '/admin/providers'
	},
	auth: {
		passkeysOptions: '/auth/passkeys/options',
		passkeysVerify: '/auth/passkeys/verify',
		mfaVerify: '/auth/mfa/verify',
		mfaSetup: '/auth/mfa/setup',
		mfaDisable: '/auth/mfa/disable',
		sessions: '/auth/sessions'
	},
	credits: {
		overview: '/credits/overview',
		plans: '/credits/plans',
		history: '/credits/history',
		identity: '/credits/go-live/identity',
		subscribe: '/credits/subscribe'
	},
	billing: {
		invoices: '/billing/invoices',
		payments: '/billing/payments',
		usage: '/billing/usage',
		subscription: '/billing/subscription',
		consumption: '/billing/consumption'
	}
};