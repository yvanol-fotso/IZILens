/** Contenus marketing : tutoriel, FAQ, carrière, partenaires, tarifs par service, questions de contact. */
const mk = {
	nav: { how: 'Comment ça marche', faq: 'FAQ', careers: 'Carrière' },
	lead: {
		sector: 'Dans quel secteur travaillez-vous ?',
		sectorOther: 'Précisez votre secteur',
		headquarters: 'Où se trouve le siège social de votre entreprise ?',
		headquartersPlaceholder: 'Ville, pays',
		markets: 'Sur combien de marchés êtes-vous présent ?',
		sectors: { crypto: 'Crypto et Web3', fintech: 'Fintech et paiements', marketplace: 'Place de marché (marketplace, e-commerce)', retail: 'Commerce électronique et vente au détail', professional: 'Services professionnels', other: 'Autre' },
		others: { gaming_goods: 'Jeux et biens virtuels', banking: 'Banques et assurances traditionnelles', trading: 'Trading et investissement', gaming: 'Gaming', ehealth: 'Santé numérique', mobility: 'Mobilité et livraison', social: 'Réseaux sociaux, rencontres et divertissement', regtech: 'RegTech, authentification et sécurité', government: 'Gouvernement', education: 'Éducation', travel: 'Voyages et hôtellerie', telecom: 'Télécom', realestate: 'Immobilier', nonprofit: 'Organisme sans but lucratif' },
		marketOptions: { none: 'Pas encore fonctionnel', one: '1 marché', few: '2-5 marchés', many: '6+ marchés' },
		invalid: 'La demande n’a pas été envoyée. Corrigez les champs suivants :',
		byEmail: 'Envoyer ma demande par e-mail',
		byEmailHint: 'Votre messagerie s’ouvre avec le texte déjà rempli ; il reste à cliquer sur Envoyer.'
	},
	partners: { title: 'Nos partenaires', text: 'Les entreprises et marques qui avancent avec nous.' },
	how: {
		title: 'Comment ça marche',
		subtitle: 'De la création de votre compte au résultat d’une vérification : le parcours IZI LENS, étape par étape.',
		stepLabel: 'Étape',
		tips: 'À retenir',
		steps: [
			{ title: 'Créez votre compte', text: 'Inscrivez votre organisation en quelques minutes. Vous accédez à votre tableau de bord avec des crédits de test et une clé sandbox.', points: ['Renseignez votre nom, votre entreprise et votre adresse e-mail professionnelle.', 'Choisissez un mot de passe d’au moins 12 caractères.', 'Confirmez votre adresse e-mail à l’aide du lien reçu.'] },
			{ title: 'Choisissez vos services', text: 'Activez uniquement les modules dont vous avez besoin.', points: ['KYC : vérification des personnes physiques.', 'KYB : vérification des entreprises et de leurs bénéficiaires effectifs.', 'Liveness & Biometrics : présence réelle et comparaison faciale.', 'Monitoring : suivi des statuts et de l’historique.'] },
			{ title: 'Testez en sandbox', text: 'Essayez les parcours avec des données de test, sans effectuer de vérification opérationnelle réelle.', points: ['Utilisez votre clé sandbox pour vos appels API.', 'Simulez des statuts et des réponses.', 'Les données sandbox et production sont séparées.'] },
			{ title: 'Soumettez une vérification', text: 'Depuis le tableau de bord ou par l’API, transmettez les informations et les documents de la personne ou de l’entreprise.', points: ['Ajoutez le recto du document (JPEG ou PNG, 8 Mo maximum) et, si nécessaire, le verso.', 'Renseignez l’identité déclarée : elle est comparée aux données lues sur le document.', 'Placez le document à plat, bien éclairé, avec les quatre coins visibles.'] },
			{ title: 'Contrôle de présence réelle', text: 'Selon le parcours, la personne reçoit un lien ou un QR code et se filme depuis son téléphone.', points: ['Autorisez l’accès à la caméra.', 'Suivez les consignes affichées à l’écran.', 'Placez-vous dans un endroit bien éclairé.'] },
			{ title: 'Consultez le résultat', text: 'Le dossier affiche son statut et les signaux de risque. Les cas incertains passent en revue manuelle.', points: ['Approuvez ou rejetez un dossier en attente de revue, avec un motif.', 'Retrouvez l’historique des événements.', 'Recevez les événements par Webhooks, selon le périmètre convenu.'] }
		],
		ctaTitle: 'Prêt à essayer ?',
		ctaDocs: 'Documentation développeur'
	},
	faq: {
		title: 'Foire aux questions',
		subtitle: 'Les réponses aux questions les plus fréquentes sur IZI LENS.',
		search: 'Rechercher une question…',
		empty: 'Aucune question ne correspond à votre recherche.',
		more: 'Vous ne trouvez pas votre réponse ?',
		moreCta: 'Contactez-nous',
		groups: [
			{ title: 'Général', items: [
				{ q: 'Qu’est-ce qu’IZI LENS ?', a: 'Une plateforme de vérification d’identité et d’entreprise développée par Kafintech Group, organisée en modules : KYC, KYB, biométrie et monitoring.' },
				{ q: 'Dois-je souscrire à tous les services ?', a: 'Non. Vous sélectionnez un seul service ou combinez plusieurs modules selon vos besoins.' },
				{ q: 'Comment démarrer ?', a: 'Créez un compte : vous accédez à votre espace avec des crédits de test et une clé sandbox.' }
			] },
			{ title: 'Vérifications', items: [
				{ q: 'Quelle différence entre KYC et KYB ?', a: 'Le KYC vérifie des personnes physiques. Le KYB vérifie des entreprises, leurs documents légaux, leurs représentants et leurs bénéficiaires effectifs.' },
				{ q: 'Que se passe-t-il si un document est illisible ?', a: 'Le contrôle de qualité le signale et une correction ou des informations complémentaires peuvent être demandées.' },
				{ q: 'Une décision humaine est-elle possible ?', a: 'Oui. Les dossiers qui le nécessitent sont orientés vers une revue manuelle.' }
			] },
			{ title: 'Intégration', items: [
				{ q: 'Comment accéder à l’API ?', a: 'Créez un compte développeur puis soumettez une demande d’accès. Les accès de production sont activés après validation par l’équipe IZI LENS.' },
				{ q: 'Puis-je tester avant de passer en production ?', a: 'Oui, l’environnement sandbox permet de tester vos intégrations avec des données de test.' }
			] },
			{ title: 'Tarifs et données', items: [
				{ q: 'Comment la facturation est-elle calculée ?', a: 'Elle tient compte de votre formule et de votre consommation réelle. Le détail figure sur la page Tarifs.' },
				{ q: 'Puis-je envoyer une pièce d’identité par le formulaire de contact ?', a: 'Non. Ne transmettez aucun document d’identité ni information sensible par ce formulaire.' }
			] }
		]
	},
	careers: {
		title: 'Carrière',
		subtitle: 'Rejoignez une équipe qui construit la confiance numérique.',
		heroTitle: 'Montez à bord et prenez part à notre aventure',
		join: 'Rejoindre IZI LENS',
		whyTitle: 'Pourquoi nous rejoindre',
		why: [
			{ title: 'Un produit utile', text: 'Aider les organisations à sécuriser leurs interactions numériques et à prévenir la fraude.' },
			{ title: 'Une ambition internationale', text: 'Kafintech Group, fondé au Canada, développe ses activités sur plusieurs marchés.' },
			{ title: 'Des domaines variés', text: 'Technologies, services financiers, paiements numériques et médias.' }
		],
		openTitle: 'Offres d’emploi',
		none: 'Aucune offre n’est publiée pour le moment. Vous pouvez nous envoyer une candidature spontanée.',
		apply: 'Postuler',
		spontaneous: 'Envoyer une candidature spontanée',
		subject: 'Candidature'
	},
	rates: {
		heroKicker: 'Tarification',
		heroTitle: 'Des offres flexibles pour vos besoins de vérification',
		heroText: 'Choisissez les modules, le volume et le niveau d’accompagnement adaptés à votre activité : abonnement mensuel et facturation à l’usage.',
		heroPoints: ['Modulaire', 'Évolutif', 'Adapté à votre secteur'],
		modulesTitle: 'Nos modules',
		modulesText: 'Activez uniquement les services dont vous avez besoin.',
		modules: { kyc: 'KYC – Identité des personnes', kyb: 'KYB – Entreprises & UBO', liveness: 'Biométrie & Liveness', aml: 'AML & Sanctions', monitoring: 'Surveillance & Monitoring', api: 'API / SDK & Intégration' },
		amlNote: 'module bientôt disponible.',
		apiNote: 'intégration API standard, ou sur mesure avec Enterprise.',
		from: 'à partir de',
		quote: 'Demander un devis',
		popular: 'Le plus populaire',
		plusUsage: '+ frais à l’usage',
		custom: 'ou devis personnalisé',
		integration: 'Frais d’intégration',
		plans: {
			starter: { audience: 'Pour les PME, startups et plateformes en croissance.', cta: 'Choisir Starter', features: ['Vérification d’identité (KYC)', 'Correspondance visage (liveness)', 'Vérification e-mail et téléphone', 'KYC réutilisable', 'Intégration API (standard)', 'Support par e-mail'] },
			business: { audience: 'Pour les fintechs, institutions de microfinance et entreprises réglementées.', cta: 'Choisir Business', features: ['Tout le plan Starter', 'Contrôle AML & Sanctions (bientôt)', 'Vérification d’adresse', 'Extraction avancée des données (OCR)', 'Surveillance continue de l’identité', 'Support prioritaire (chat et e-mail)'] },
			enterprise: { audience: 'Pour les banques, opérateurs et grands comptes internationaux.', cta: 'Demander un devis', features: ['Tous les modules (KYC, KYB ; AML bientôt)', 'Règles de voyage et contrôles avancés', 'Gestion des volumes élevés', 'SLA et support dédié 24/7', 'Intégrations sur mesure', 'Accompagnement conformité'] }
		},
		usageTitle: 'Tarification à l’usage (par vérification)',
		usageText: 'Des tarifs transparents, dégressifs selon vos volumes.',
		tiles: { kyc: { name: 'KYC – Personne', per: 'par vérification' }, kyb: { name: 'KYB – Entreprise', per: 'par dossier' }, biometrics: { name: 'Biométrie / Liveness', per: 'par session' }, data_check: { name: 'Vérification de données (e-mail, téléphone)', per: 'par requête' }, monitoring: { name: 'Surveillance & Monitoring', per: 'par mois' } },
		benefits: [
			{ title: 'Tarification dégressive', text: 'Des prix plus avantageux selon vos volumes.' },
			{ title: 'Offre sur mesure', text: 'Combinez les modules selon vos besoins.' },
			{ title: 'Accompagnement dédié', text: 'De l’intégration au support.' },
			{ title: 'Conformité et sécurité', text: 'Protection des données et traçabilité.' }
		]
	}
};

export default mk;
