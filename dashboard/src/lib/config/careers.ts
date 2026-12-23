/**
 * Offres d'emploi publiées sur /careers. Liste vide = la page invite aux candidatures spontanées.
 * Exemple : { title: { fr: 'Développeur Full-Stack', en: 'Full-stack developer' }, location: 'Douala', type: 'CDI' }
 */
export interface JobOffer { title: { fr: string; en: string }; location: string; type: string }

export const JOB_OFFERS: JobOffer[] = [];
