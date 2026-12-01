import type { Component } from 'svelte';
import { FileCheck2, Building2, ScanFace, Fingerprint, ShieldAlert, KeyRound } from '@lucide/svelte';
import type { ModuleId, SessionUser } from '$lib/types';

export interface ModuleDef {
	id: ModuleId;
	/**
	 * Affichage uniquement : live = « Actif », soon = badge « Bientôt ».
	 * KYB et Liveness sont fonctionnels (backend + écrans) mais affichés « Bientôt » : pour les présenter comme
	 * disponibles, passez simplement leur status à 'live' ici (et retirez `soon` dans navigation.ts).
	 */
	status: 'live' | 'soon';
	icon: Component<any>;
	href: string;
}

export const MODULES: ModuleDef[] = [
	{ id: 'kyc', status: 'live', icon: FileCheck2, href: '/app/verifications' },
	{ id: 'kyb', status: 'soon', icon: Building2, href: '/app/kyb' },
	{ id: 'liveness', status: 'soon', icon: ScanFace, href: '/app/liveness' },
	{ id: 'api', status: 'live', icon: KeyRound, href: '/app/api-keys' },
	{ id: 'biometrics', status: 'soon', icon: Fingerprint, href: '/app/biometrics' },
	{ id: 'aml', status: 'soon', icon: ShieldAlert, href: '/app/aml' }
];

export function moduleEnabled(user: SessionUser | null | undefined, id: ModuleId): boolean {
	if (!user) return false;
	if (user.role === 'super_admin') return true;
	const enabled = user.organization?.enabled_modules ?? ['kyc', 'kyb', 'liveness', 'api'];
	return enabled.includes(id);
}
