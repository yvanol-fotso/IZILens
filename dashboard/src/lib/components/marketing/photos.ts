/**
 * Photos du designer, partagées par toutes les routes (marketing).
 * Dossier : static/marketing/share/  →  URL publique : /marketing/share/<fichier>
 */
export const PHOTO_BASE = '/marketing/share';

export type PhotoId =
	| 'payment' | 'fingerprint' | 'airport' | 'developer' | 'night' | 'business'
	| 'faceScan' | 'verify' | 'flow' | 'scanId' | 'passport';

export interface PhotoDef { file: string; w: number; h: number; /** object-position (cadrage du sujet) */ pos?: string }

export const PHOTOS: Record<PhotoId, PhotoDef> = {
	payment: { file: 'IMG_01.jpg', w: 2000, h: 1333, pos: '40% 50%' },
	fingerprint: { file: 'IMG_02.jpg', w: 2000, h: 1335, pos: '55% 40%' },
	airport: { file: 'IMG_03.jpg', w: 2400, h: 1792, pos: '40% 40%' },
	developer: { file: 'IMG_04.jpg', w: 2304, h: 1856, pos: '45% 45%' },
	night: { file: 'IMG_09.png', w: 2048, h: 1152, pos: '75% 40%' },
	business: { file: 'IMG_10.png', w: 1402, h: 1122, pos: '50% 40%' },
	faceScan: { file: 'IMG_11.jpg', w: 3168, h: 1344, pos: '82% 40%' },
	verify: { file: 'IMG_12.webp', w: 1024, h: 1024, pos: '50% 40%' },
	flow: { file: 'IMG_17.webp', w: 1536, h: 1024, pos: '50% 50%' },
	scanId: { file: 'IMG_18.png', w: 1712, h: 1360, pos: '50% 50%' },
	passport: { file: 'IMG_19.webp', w: 1536, h: 1024, pos: '50% 35%' }
};

export const photoSrc = (id: PhotoId) => `${PHOTO_BASE}/${PHOTOS[id].file}`;

/** Photos propres à chaque service (page /services/[slug]) : 6 par service, toutes différentes. */
export const SERVICE_PHOTOS: Record<string, PhotoId[]> = {
	kyc: ['scanId', 'passport', 'verify', 'airport', 'payment', 'flow'],
	kyb: ['business', 'night', 'flow', 'developer', 'payment', 'verify'],
	liveness: ['fingerprint', 'faceScan', 'verify', 'night', 'scanId', 'passport'],
	monitoring: ['night', 'developer', 'business', 'flow', 'faceScan', 'fingerprint']
};
