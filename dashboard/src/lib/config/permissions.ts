import type { Role } from '$lib/types';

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

const MATRIX: Partial<Record<Role, readonly Permission[]>> = {
	super_admin: [...CLIENT, 'admin:access'],
	admin: CLIENT,
	integration: ['cases:read', 'cases:create']
};

export function can(role: Role | undefined | null, permission: Permission): boolean {
	return !!role && !!MATRIX[role]?.includes(permission);
}
