import type mkFr from './mk.fr';

const mk: typeof mkFr = {
	nav: { how: 'How it works', faq: 'FAQ', careers: 'Careers' },
	lead: {
		sector: 'What industry are you in?',
		sectorOther: 'Specify your industry',
		headquarters: 'Where is your company headquartered?',
		headquartersPlaceholder: 'City, country',
		markets: 'How many markets do you operate in?',
		sectors: { crypto: 'Crypto and Web3', fintech: 'Fintech and payments', marketplace: 'Marketplace', retail: 'E-commerce and retail', professional: 'Professional services', other: 'Other' },
		others: { gaming_goods: 'Games and virtual goods', banking: 'Traditional banking and insurance', trading: 'Trading and investment', gaming: 'Gaming', ehealth: 'Digital health', mobility: 'Mobility and delivery', social: 'Social media, dating and entertainment', regtech: 'RegTech, authentication and security', government: 'Government', education: 'Education', travel: 'Travel and hospitality', telecom: 'Telecom', realestate: 'Real estate', nonprofit: 'Non-profit organization' },
		marketOptions: { none: 'Not operating yet', one: '1 market', few: '2-5 markets', many: '6+ markets' },
		invalid: 'Your request was not sent. Please fix these fields:',
		byEmail: 'Send my request by email',
		byEmailHint: 'Your mail app opens with the text filled in; you only need to press Send.'
	},
	partners: { title: 'Our partners', text: 'The companies and brands moving forward with us.' },
	how: {
		title: 'How it works',
		subtitle: 'From account creation to a verification result: the IZI LENS journey, step by step.',
		stepLabel: 'Step',
		tips: 'Key points',
		steps: [
			{ title: 'Create your account', text: 'Register your organization in a few minutes. You get your dashboard with test credits and a sandbox key.', points: ['Enter your name, company and work email.', 'Choose a password of at least 12 characters.', 'Confirm your email with the link you receive.'] },
			{ title: 'Choose your services', text: 'Enable only the modules you need.', points: ['KYC: verification of individuals.', 'KYB: verification of businesses and beneficial owners.', 'Liveness & Biometrics: real presence and face match.', 'Monitoring: statuses and history.'] },
			{ title: 'Test in the sandbox', text: 'Try the journeys with test data, without running real operational checks.', points: ['Use your sandbox key for API calls.', 'Simulate statuses and responses.', 'Sandbox and production data are separate.'] },
			{ title: 'Submit a verification', text: 'From the dashboard or the API, send the details and documents of the person or business.', points: ['Add the front of the document (JPEG or PNG, 8 MB max) and the back if needed.', 'Enter the declared identity: it is compared with the data read on the document.', 'Lay the document flat, well lit, with all four corners visible.'] },
			{ title: 'Liveness check', text: 'Depending on the journey, the person receives a link or QR code and films themselves with their phone.', points: ['Allow camera access.', 'Follow the on-screen instructions.', 'Stand in a well-lit place.'] },
			{ title: 'Read the result', text: 'The case shows its status and risk signals. Uncertain cases go to manual review.', points: ['Approve or reject a case awaiting review, with a reason.', 'Browse the event history.', 'Receive events through Webhooks, depending on the agreed scope.'] }
		],
		ctaTitle: 'Ready to try it?',
		ctaDocs: 'Developer documentation'
	},
	faq: {
		title: 'Frequently asked questions',
		subtitle: 'Answers to the most common questions about IZI LENS.',
		search: 'Search a question…',
		empty: 'No question matches your search.',
		more: 'Can’t find your answer?',
		moreCta: 'Contact us',
		groups: [
			{ title: 'General', items: [
				{ q: 'What is IZI LENS?', a: 'An identity and business verification platform built by Kafintech Group, organized in modules: KYC, KYB, biometrics and monitoring.' },
				{ q: 'Do I have to subscribe to every service?', a: 'No. Pick a single service or combine several modules.' },
				{ q: 'How do I get started?', a: 'Create an account: you get test credits and a sandbox key.' }
			] },
			{ title: 'Verifications', items: [
				{ q: 'What is the difference between KYC and KYB?', a: 'KYC verifies individuals. KYB verifies businesses, their legal documents, representatives and beneficial owners.' },
				{ q: 'What if a document is unreadable?', a: 'The quality check flags it and a correction or more information can be requested.' },
				{ q: 'Can a human make the decision?', a: 'Yes. Cases that need it are routed to manual review.' }
			] },
			{ title: 'Integration', items: [
				{ q: 'How do I access the API?', a: 'Create a developer account and request access. Production access is enabled after review by the IZI LENS team.' },
				{ q: 'Can I test before going live?', a: 'Yes, the sandbox lets you test integrations with test data.' }
			] },
			{ title: 'Pricing and data', items: [
				{ q: 'How is billing calculated?', a: 'It depends on your plan and actual usage. See the Pricing page.' },
				{ q: 'Can I send an ID document through the contact form?', a: 'No. Do not send identity documents or sensitive information through it.' }
			] }
		]
	},
	careers: {
		title: 'Careers',
		subtitle: 'Join a team building digital trust.',
		heroTitle: 'Come aboard and share our journey',
		join: 'Join IZI LENS',
		whyTitle: 'Why join us',
		why: [
			{ title: 'A useful product', text: 'Helping organizations secure digital interactions and prevent fraud.' },
			{ title: 'An international ambition', text: 'Kafintech Group, founded in Canada, operates across several markets.' },
			{ title: 'Varied fields', text: 'Technology, financial services, digital payments and media.' }
		],
		openTitle: 'Job openings',
		none: 'No openings are published right now. You can send us a spontaneous application.',
		apply: 'Apply',
		spontaneous: 'Send a spontaneous application',
		subject: 'Application'
	},
	rates: {
		heroKicker: 'Pricing',
		heroTitle: 'Flexible offers for your verification needs',
		heroText: 'Choose the modules, volume and support level that fit your business: monthly subscription plus usage-based billing.',
		heroPoints: ['Modular', 'Scalable', 'Fits your industry'],
		modulesTitle: 'Our modules',
		modulesText: 'Enable only the services you need.',
		modules: { kyc: 'KYC – Individual identity', kyb: 'KYB – Businesses & UBO', liveness: 'Biometrics & Liveness', aml: 'AML & Sanctions', monitoring: 'Monitoring', api: 'API / SDK & Integration' },
		amlNote: 'module coming soon.',
		apiNote: 'standard API integration, or custom with Enterprise.',
		from: 'from',
		quote: 'Request a quote',
		popular: 'Most popular',
		plusUsage: '+ usage fees',
		custom: 'or custom quote',
		integration: 'Integration fee',
		plans: {
			starter: { audience: 'For SMEs, startups and growing platforms.', cta: 'Choose Starter', features: ['Identity verification (KYC)', 'Face match (liveness)', 'Email and phone verification', 'Reusable KYC', 'API integration (standard)', 'Email support'] },
			business: { audience: 'For fintechs, microfinance institutions and regulated businesses.', cta: 'Choose Business', features: ['Everything in Starter', 'AML & Sanctions screening (soon)', 'Address verification', 'Advanced data extraction (OCR)', 'Ongoing identity monitoring', 'Priority support (chat and email)'] },
			enterprise: { audience: 'For banks, operators and large international accounts.', cta: 'Request a quote', features: ['All modules (KYC, KYB; AML soon)', 'Travel rule and advanced checks', 'High-volume handling', 'SLA and dedicated 24/7 support', 'Custom integrations', 'Compliance guidance'] }
		},
		usageTitle: 'Usage pricing (per verification)',
		usageText: 'Transparent rates that decrease with volume.',
		tiles: { kyc: { name: 'KYC – Person', per: 'per verification' }, kyb: { name: 'KYB – Business', per: 'per case' }, biometrics: { name: 'Biometrics / Liveness', per: 'per session' }, data_check: { name: 'Data verification (email, phone)', per: 'per request' }, monitoring: { name: 'Monitoring', per: 'per month' } },
		benefits: [
			{ title: 'Volume pricing', text: 'Better rates as your volume grows.' },
			{ title: 'Tailored offer', text: 'Combine modules to fit your needs.' },
			{ title: 'Dedicated guidance', text: 'From integration to support.' },
			{ title: 'Compliance and security', text: 'Data protection and traceability.' }
		]
	}
};

export default mk;
