import type { Component } from 'svelte';
import type { Permission } from './permissions';

export type ColType = 'text' | 'mono' | 'date' | 'datetime' | 'money' | 'number' | 'percent' | 'status' | 'risk' | 'bool' | 'list' | 'badge' | 'file';
export interface Col { key: string; type?: ColType; link?: boolean; currencyKey?: string }

export type FieldType = 'text' | 'textarea' | 'number' | 'select' | 'multiselect' | 'switch' | 'date' | 'email' | 'password' | 'url' | 'file' | 'repeater' | 'staff';
export interface Field {
	name: string; type: FieldType; options?: string[]; required?: boolean; hint?: string; min?: number; max?: number;
 accept?: string; multiple?: boolean;
 fields?: Field[];
 from?: string;
 secret?: boolean;
}

export interface Action {
	id: string; method: 'POST' | 'PATCH' | 'PUT' | 'DELETE'; path: string; permission: Permission;
	tone?: 'danger' | 'brand' | 'default';
 reason?: boolean;
 critical?: boolean;
	fields?: Field[];
 when?: { key: string; in: string[] };
}
export interface Filter { key: string; type: 'search' | 'select' | 'range'; options?: string[] }
export interface Section { key: string; fields: { key: string; type?: ColType }[] }
export interface Related { key: string; path: string; cols: Col[] }

export interface ResourceDef {
	key: string; scope: 'admin' | 'client'; endpoint: string; read: Permission; icon?: Component<any>;
	cols: Col[]; filters?: Filter[]; pageSize?: number;
	create?: { permission: Permission; fields: Field[]; path?: string };
 edit?: boolean;
	actions?: Action[];
 detail?: false | { sections: Section[]; related?: Related[] };
 detailHref?: string;
	exportable?: boolean;
}

export const exportHref = (def: ResourceDef, format: 'csv' | 'xlsx' | 'pdf', qs = '') => `/api/${def.scope === 'admin' ? 'admin' : 'v1'}${def.endpoint}/export?format=${format}${qs ? '&' + qs : ''}`;
export const humanize = (k: string) => k.replace(/[_\-.]/g, ' ').replace(/^./, (c) => c.toUpperCase());
