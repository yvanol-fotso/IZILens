import type { Component } from 'svelte';
import { FileCheck2, Building2, ScanFace, Fingerprint, ShieldAlert, KeyRound } from '@lucide/svelte';
import type { ModuleId, SessionUser } from '$lib/types';
import { FEATURES, type FeatureKey } from './features';

export interface ModuleDef {
	id: ModuleId;
	/** Dérivé de lib/config/features.ts (le seul fichier à modifier pour ouvrir une fonctionnalité). */
	status: 'live' | 'soon';
	icon: Component<any>;
	href: string;
}

const def = (id: ModuleId, feature: FeatureKey, icon: Component<any>, href: string): ModuleDef => ({
	id,
	status: FEATURES[feature] === 'live' ? 'live' : 'soon',
	icon,
	href
});

export const MODULES: ModuleDef[] = [
	def('kyc', 'verifications', FileCheck2, '/app/verifications'),
	def('kyb', 'kyb', Building2, '/app/kyb'),
	def('liveness', 'liveness', ScanFace, '/app/verifications/new'),
	def('api', 'apiKeys', KeyRound, '/app/api-keys'),
	def('biometrics', 'biometrics', Fingerprint, '/app/biometrics'),
	def('aml', 'aml', ShieldAlert, '/app/aml')
];

export function moduleEnabled(user: SessionUser | null | undefined, id: ModuleId): boolean {
	if (!user) return false;
	if (user.role === 'super_admin') return true;
	const enabled = user.organization?.enabled_modules ?? ['kyc', 'kyb', 'liveness', 'api'];
	return enabled.includes(id);
}
