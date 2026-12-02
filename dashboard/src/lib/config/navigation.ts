import type { Component } from 'svelte';
import {
	LayoutDashboard, FileCheck2, FilePlus2, ScanFace, Fingerprint, ShieldAlert, ChartColumn,
	KeyRound, Users, ScrollText, Settings, Code, Building2, Megaphone, Server, UserCog, Gauge,
	CreditCard, Building, Bell
} from '@lucide/svelte';
import { isSoon, type FeatureKey } from './features';
import type { ModuleId, Role } from '$lib/types';
import { can, type Permission } from './permissions';

export interface NavItem {
	key: string; // clé i18n sous app.nav.*
	href: string;
	icon: Component<any>;
	permission?: Permission;
	module?: ModuleId;
	/** Clé de lib/config/features.ts : « soon » = verrouillé (badge + clic bloqué). */
	feature?: FeatureKey;
	/** Libellés propres (sinon app.nav.<key>). */
	labels?: { fr: string; en: string };
	exact?: boolean;
}
export interface NavGroup {
	key: string; // clé i18n sous app.groups.*
	items: NavItem[];
}

export const isLocked = (item: NavItem): boolean => isSoon(item.feature);

/** Navigation du tableau de bord client (organisation). */
export const appNav: NavGroup[] = [
	{
		key: 'main',
		items: [
			{ key: 'overview', href: '/app', icon: LayoutDashboard, exact: true, feature: 'overview' },
			{ key: 'verifications', href: '/app/verifications', icon: FileCheck2, permission: 'cases:read', exact: true, feature: 'verifications' },
			{ key: 'newVerification', href: '/app/verifications/new', icon: FilePlus2, permission: 'cases:create', feature: 'verifications' },
			{ key: 'analytics', href: '/app/analytics', icon: ChartColumn, permission: 'cases:read', feature: 'analytics' }
		]
	},
	{
		key: 'modules',
		items: [
			{ key: 'kyb', href: '/app/kyb', icon: Building, module: 'kyb', feature: 'kyb' },
			{ key: 'liveness', href: '/app/liveness', icon: ScanFace, module: 'liveness', feature: 'liveness' },
			// Biométrie = empreinte digitale (distinct du liveness / détection faciale).
			{ key: 'biometrics', href: '/app/biometrics', icon: Fingerprint, module: 'biometrics', feature: 'biometrics' },
			{ key: 'aml', href: '/app/aml', icon: ShieldAlert, module: 'aml', feature: 'aml' }
		]
	},
	{
		key: 'workspace',
		items: [
			{ key: 'apiKeys', href: '/app/api-keys', icon: KeyRound, permission: 'keys:manage', feature: 'apiKeys' },
			{ key: 'developers', href: '/app/developers', icon: Code, feature: 'developers' },
			{ key: 'team', href: '/app/team', icon: Users, permission: 'users:manage', feature: 'team' },
			{ key: 'audit', href: '/app/audit', icon: ScrollText, permission: 'audit:read', feature: 'audit' },
			{ key: 'settings', href: '/app/settings', icon: Settings, feature: 'settings' }
		]
	},
	{
		key: 'billing_group',
		items: [{ key: 'billing', href: '/app/billing', icon: CreditCard, permission: 'billing:read', feature: 'billing' }]
	}
];

/** Navigation de l'espace Kafintech (super_admin) : une seule liste, sans sections. */
export const adminNav: NavItem[] = [
	{ key: 'adminSummary', href: '/app/admin', icon: Gauge, exact: true, feature: 'adminSummary', labels: { fr: 'Synthèse', en: 'Summary' } },
	{ key: 'adminOrganizations', href: '/app/admin/tenants', icon: Building2, feature: 'adminOrganizations', labels: { fr: 'Organisations', en: 'Organizations' } },
	{ key: 'adminKyc', href: '/app/admin/kyc', icon: FileCheck2, feature: 'adminKyc', labels: { fr: 'KYC · Vérifications', en: 'KYC · Verifications' } },
	{ key: 'adminKyb', href: '/app/admin/kyb', icon: Building, feature: 'adminKyb', labels: { fr: 'KYB · Entreprises', en: 'KYB · Companies' } },
	{ key: 'adminLiveness', href: '/app/admin/liveness', icon: ScanFace, feature: 'adminLiveness', labels: { fr: 'Liveness & visage', en: 'Liveness & face' } },
	{ key: 'adminDevelopers', href: '/app/admin/developers', icon: Code, feature: 'adminDevelopers', labels: { fr: 'Développeurs', en: 'Developers' } },
	{ key: 'adminPricing', href: '/app/admin/pricing', icon: CreditCard, feature: 'adminPricing', labels: { fr: 'Abonnements', en: 'Subscriptions' } },
	{ key: 'adminMembers', href: '/app/admin/members', icon: UserCog, feature: 'adminMembers', labels: { fr: 'Membres Kafintech', en: 'Kafintech members' } },
	{ key: 'adminNotifications', href: '/app/admin/notifications', icon: Bell, feature: 'adminNotifications', labels: { fr: 'Notifications', en: 'Notifications' } },
	{ key: 'adminAnnouncements', href: '/app/admin/announcements', icon: Megaphone, feature: 'adminAnnouncements', labels: { fr: 'Annonces', en: 'Announcements' } },
	{ key: 'adminAudit', href: '/app/admin/audit', icon: ScrollText, feature: 'adminAudit', labels: { fr: 'Journal d’audit', en: 'Audit log' } },
	{ key: 'adminSystem', href: '/app/admin/system', icon: Server, feature: 'adminSystem', labels: { fr: 'Système', en: 'System' } },
	{ key: 'adminSettings', href: '/app/settings', icon: Settings, labels: { fr: 'Paramètres', en: 'Settings' } }
];

/** Verrouillage côté serveur : une adresse « Bientôt » ouverte directement est refusée. */
export function lockedPath(pathname: string): boolean {
	const all = [...appNav.flatMap((g) => g.items), ...adminNav];
	return all.some((i) => isLocked(i) && !all.some((o) => !isLocked(o) && o.href === i.href) && (pathname === i.href || pathname.startsWith(i.href + '/')));
}

export function visibleGroups(
	nav: NavGroup[] | NavItem[],
	user?: { role?: Role | null } | null
): NavGroup[] {
	const groups: NavGroup[] =
		nav.length > 0 && 'items' in nav[0]
			? (nav as NavGroup[])
			: [{ key: 'admin', items: nav as NavItem[] }];

	return groups
		.map((g) => ({
			...g,
			items: g.items.filter((i) => !i.permission || can(user?.role, i.permission))
		}))
		.filter((g) => g.items.length > 0);
}

export interface MarketingLink { key: string; href: string; enabled: boolean }
export const marketingNav: MarketingLink[] = [
	{ key: 'solutions', href: '/solutions', enabled: true },
	{ key: 'developers', href: '/developers', enabled: true },
	{ key: 'resources', href: '/resources', enabled: true },
	{ key: 'pricing', href: '/pricing', enabled: true },
	{ key: 'about', href: '/about', enabled: true },
	{ key: 'contact', href: '/contact', enabled: true }
];

export type { Role };
