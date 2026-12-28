/**
 * Partenaires. Logo : déposer le fichier dans static/marketing/partners/ puis renseigner `logo`.
 * Sans logo, le nom est affiché. `home: true` = bande sous l'image d'accueil. La page « À propos » affiche tout.
 */
export interface Partner { name: string; logo?: string; url?: string; home?: boolean }

const dir = '/marketing/partners';

export const PARTNERS: Partner[] = [
	{ name: 'IZI COINS', home: true }, // logo à fournir, ex. logo: `${dir}/izi-coins.webp`
	{ name: 'IZI ONE', logo: `${dir}/izi-one.webp`, home: true },
	{ name: 'IZI TRUST CAPITAL', logo: `${dir}/izi-trust-capital.webp`, home: true },
	{ name: 'IZI FLOW', logo: `${dir}/izi-flow.webp`, home: true },
	{ name: 'IZI LIFE MARKET', logo: `${dir}/easy-life-market.webp`, home: true },
	{ name: 'IZI LIFE Pay', logo: `${dir}/izi-life-pay.webp` },
	{ name: 'Kafintech Group', logo: `${dir}/kafintech-group.webp` },
	{ name: 'Bin & Beyond', logo: `${dir}/bin-and-beyond.webp` },
	{ name: 'IZI Sport Academy', logo: `${dir}/izi-sport-academy.webp` }
];
