import type { Role } from '$lib/types';

/**
 * Ce que l'interface affiche selon le type de compte. Il n'y a plus de gestion des rôles : un compte est soit un
 * client (`admin` de son organisation), soit l'équipe Kafintech (`super_admin`). Le backend reste l'autorité.
 */
const CLIENT = [
	'cases:read',
	'cases:create',
	'cases:decide',
	'keys:manage',
	'kyb:read',
	'kyb:create',
	'monitoring:read',
	'biometrics:use',
	'billing:read'
] as const;

export type Permission = (typeof CLIENT)[number] | 'admin:access';

// Comptes historiques à droits réduits encore acceptés par le backend.
const MATRIX: Partial<Record<Role, readonly Permission[]>> = {
	super_admin: [...CLIENT, 'admin:access'],
	admin: CLIENT,
	reviewer: ['cases:read', 'cases:decide'],
	viewer: ['cases:read'],
	integration: ['cases:read', 'cases:create']
};

export function can(role: Role | undefined | null, permission: Permission): boolean {
	return !!role && !!MATRIX[role]?.includes(permission);
}
