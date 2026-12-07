<script lang="ts">
	import { Download, KeyRound, Rocket, FlaskConical, FilePlus2, Building } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Badge, Card, CodeBlock } from '$lib/components/shared';

	let { apiBase, healthy, credits, coverage }: { apiBase: string; healthy: boolean; credits: Record<string, any> | null; coverage: Record<string, any>[] } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);

	type Sc = 'kyc' | 'video' | 'link' | 'kyb';
	let sc = $state<Sc>('kyc');
	let lang = $state<'curl' | 'python' | 'js'>('curl');
	const live = $derived(credits?.live_status === 'live');
	const KEY = $derived(live ? 'izl_live_XXXXXXXX' : 'izl_test_XXXXXXXX');

	const scenarios = $derived([
		{ id: 'kyc' as Sc, t: L('1 · KYC', '1 · KYC'), d: L('Recto / verso, choix du pays et du document. Aucun liveness.', 'Front / back, country and document type. No liveness.'), cost: `${credits?.costs?.kyc ?? 1}` },
		{ id: 'video' as Sc, t: L('2 · KYC + liveness (vidéo)', '2 · KYC + liveness (video)'), d: L('Vous importez la ou les vidéos de la personne.', 'You upload the person’s video(s).'), cost: `${(credits?.costs?.kyc ?? 1) + (credits?.costs?.liveness ?? 1)}` },
		{ id: 'link' as Sc, t: L('3 · KYC + liveness (lien / QR)', '3 · KYC + liveness (link / QR)'), d: L('Un lien ou QR code envoyé à votre client, qui se filme lui-même.', 'A link or QR code sent to your customer, who films themselves.'), cost: `${(credits?.costs?.kyc ?? 1) + (credits?.costs?.liveness ?? 1)}` },
		{ id: 'kyb' as Sc, t: '4 · KYB', d: L('Vérification d’une entreprise : registre, dirigeants, bénéficiaires.', 'Company verification: registry, directors, beneficial owners.'), cost: `${credits?.costs?.kyb ?? 3}` }
	]);

	const H = $derived(`-H "X-API-Key: ${KEY}"`);
	const doc = `-F country_code=CM -F document_type=cni_cm -F reference=ORDER-1042 \\\n  -F front=@recto.jpg -F back=@verso.jpg`;
	const code = $derived<Record<Sc, Record<'curl' | 'python' | 'js', string>>>({
		kyc: {
			curl: `# 1. Créer le dossier (202 : l'analyse démarre)\ncurl -X POST ${apiBase}/kyc/cases ${H} \\\n  ${doc}\n\n# 2. Lire le résultat (ou recevoir le webhook case.status_changed)\ncurl ${apiBase}/kyc/cases/<case_id> ${H}\ncurl ${apiBase}/kyc/cases/<case_id>/result ${H}`,
			python: `from izilens import IziLens\niz = IziLens("${KEY}", "${apiBase}")\n\ncase = iz.kyc("CM", "cni_cm", "recto.jpg", "verso.jpg", reference="ORDER-1042")\nprint(iz.wait(case["id"])["status"])   # verified | manual_review | not_verified ...\nprint(iz.result(case["id"]))`,
			js: `import { IziLens } from './izilens.mjs';\nconst iz = new IziLens('${KEY}', '${apiBase}');\n\nconst c = await iz.kyc({ country: 'CM', documentType: 'cni_cm', front: 'recto.jpg', back: 'verso.jpg', reference: 'ORDER-1042' });\nconsole.log((await iz.wait(c.id)).status);\nconsole.log(await iz.result(c.id));`
		},
		video: {
			curl: `# 1. Dossier avec le parcours « document + liveness »\ncurl -X POST ${apiBase}/kyc/cases ${H} \\\n  ${doc} \\\n  -F journey_code=kyc_liveness\n\n# 2. Attendre status = in_progress (document lu), puis envoyer la / les vidéos\ncurl -X POST ${apiBase}/kyc/cases/<case_id>/liveness/video ${H} \\\n  -F video=@video.mp4 -F video_2=@video2.mp4   # video_2 facultative\n# → { status, liveness_status, face_match_status, similarity }`,
			python: `out = iz.kyc_liveness_video("CM", "cni_cm", "recto.jpg", "verso.jpg", "video.mp4")\nprint(out["liveness"])   # liveness_status, face_match_status, similarity`,
			js: `const out = await iz.kycLivenessVideo({ country: 'CM', documentType: 'cni_cm', front: 'recto.jpg', back: 'verso.jpg', video: 'video.mp4' });\nconsole.log(out.liveness);`
		},
		link: {
			curl: `# 1. Dossier avec le parcours « document + liveness »\ncurl -X POST ${apiBase}/kyc/cases ${H} \\\n  ${doc} \\\n  -F journey_code=kyc_liveness\n\n# 2. Attendre status = in_progress, puis générer le lien (valable une seule fois)\ncurl -X POST ${apiBase}/kyc/cases/<case_id>/liveness ${H} \\\n  -H "Content-Type: application/json" \\\n  -d '{"email":"client@exemple.com","language":"fr"}'\n# → { url, qr_svg, expires_at } : envoyez url ou affichez qr_svg à votre client\n\n# 3. Suivre le résultat\ncurl ${apiBase}/kyc/cases/<case_id>/liveness ${H}`,
			python: `out = iz.kyc_liveness_link("CM", "cni_cm", "recto.jpg", "verso.jpg", email="client@exemple.com")\nprint(out["link"]["url"])          # à envoyer au client (out["link"]["qr_svg"] pour le QR)\n# plus tard : iz.liveness_status(out["case"]["id"])`,
			js: `const out = await iz.kycLivenessLink({ country: 'CM', documentType: 'cni_cm', front: 'recto.jpg', back: 'verso.jpg', email: 'client@exemple.com' });\nconsole.log(out.link.url);`
		},
		kyb: {
			curl: `curl -X POST ${apiBase}/kyb/cases ${H} \\\n  -F company_name="Acme SARL" -F registration_number="RC/DLA/2020/B/1234" -F country_code=CM \\\n  -F directors='[{"full_name":"Jean Doe","role":"Gérant","nationality":"CM"}]' \\\n  -F registration_certificate=@rccm.pdf -F articles_of_association=@statuts.pdf\n\ncurl ${apiBase}/kyb/cases/<case_id> ${H}`,
			python: `kyb = iz.kyb("Acme SARL", "RC/DLA/2020/B/1234", "CM", "rccm.pdf")\nprint(iz.kyb_case(kyb["id"])["status"])`,
			js: `const k = await iz.kyb({ companyName: 'Acme SARL', registrationNumber: 'RC/DLA/2020/B/1234', country: 'CM', registrationCertificate: 'rccm.pdf' });\nconsole.log((await iz.kybCase(k.id)).status);`
		}
	});
	const testHref = $derived(sc === 'kyb' ? '/app/kyb/new' : `/app/verifications/new${sc === 'kyc' ? '' : `?liveness=${sc}`}`);

	const byCountry = $derived.by(() => {
		const m = new Map<string, Record<string, any>[]>();
		for (const c of coverage) m.set(c.country_code, [...(m.get(c.country_code) ?? []), c]);
		return [...m.entries()];
	});
	const errors = [
		['401', 'UNAUTHORIZED', L('Clé absente, invalide ou révoquée', 'Missing, invalid or revoked key')],
		['402', 'INSUFFICIENT_CREDITS', L('Solde épuisé : rechargez dans Facturation', 'Balance exhausted: top up in Billing')],
		['403', 'MODULE_NOT_ENABLED', L('Module absent de votre forfait', 'Module not in your plan')],
		['409', 'INVALID_STATE', L('Dossier pas encore prêt (document en cours de lecture) ou déjà décidé', 'Case not ready yet (document still being read) or already decided')],
		['422', 'DOCUMENT_NOT_SUPPORTED', L('Pays / document non pris en charge : voir la liste ci-dessous', 'Country / document not supported: see the list below')]
	];
	const statuses = ['processing', 'in_progress', 'manual_review', 'verified', 'not_verified', 'action_required', 'failed', 'expired'];
</script>

<div class="stack">
	<Card title={L('Démarrer', 'Get started')}>
		<div class="hero">
			<div class="cell"><small>{L('Adresse de l’API', 'API base URL')}</small><code>{apiBase}</code><Badge tone={healthy ? 'success' : 'danger'} dot>{healthy ? L('Disponible', 'Available') : L('Indisponible', 'Down')}</Badge></div>
			<div class="cell"><small>{L('Authentification', 'Authentication')}</small><code>X-API-Key: {KEY}</code><span class="muted">{live ? L('Environnement Live', 'Live environment') : L('Environnement Sandbox', 'Sandbox environment')}</span></div>
			<div class="cell"><small>{L('Crédits', 'Credits')}</small><b class="big">{credits?.credits_balance ?? 0}</b><span class="muted">{#if credits}KYC {credits.costs.kyc} · Liveness {credits.costs.liveness} · KYB {credits.costs.kyb}{/if}</span></div>
		</div>
		<ol class="flow">
			<li><KeyRound size={16} /><span>{L('Générez votre clé Sandbox', 'Generate your Sandbox key')} — <a href="/app/api-keys">{L('Clés API', 'API keys')}</a></span></li>
			<li><FlaskConical size={16} /><span>{L('Testez avec vos crédits de test (scénarios ci-dessous ou interface)', 'Test with your test credits (scenarios below or the UI)')}</span></li>
			<li><Rocket size={16} /><span>{live ? L('Vous êtes en Live : utilisez votre clé Live.', 'You are live: use your Live key.') : L('Prêt ? Validez votre identité et un forfait : ', 'Ready? Validate your identity and a plan: ')}{#if !live}<a href="/app/billing">{L('Passer en Live', 'Go live')}</a>{/if}</span></li>
		</ol>
		<div class="dl">
			<a href="/app/developers/sdk/python"><Download size={15} />izilens.py</a>
			<a href="/app/developers/sdk/js"><Download size={15} />izilens.mjs</a>
			<span class="muted">{L('Clients prêts à l’emploi pour les 4 scénarios.', 'Ready-made clients for the 4 scenarios.')}</span>
		</div>
	</Card>

	<Card title={L('Scénarios', 'Scenarios')} description={L('Quatre parcours indépendants : aucun n’impose l’autre. Choisissez celui de votre produit.', 'Four independent flows: none requires another. Pick the one that fits your product.')}>
		<div class="tabs" role="tablist">
			{#each scenarios as s (s.id)}
				<button type="button" role="tab" aria-selected={sc === s.id} class:on={sc === s.id} onclick={() => (sc = s.id)}><b>{s.t}</b><small>{s.d}</small><em>{s.cost} {L('crédit(s)', 'credit(s)')}</em></button>
			{/each}
		</div>
		<div class="langs">
			{#each ['curl', 'python', 'js'] as const as l (l)}<button type="button" class:on={lang === l} onclick={() => (lang = l)}>{l === 'js' ? 'JavaScript' : l === 'python' ? 'Python' : 'cURL'}</button>{/each}
			<a class="try" href={testHref}>{#if sc === 'kyb'}<Building size={15} />{:else}<FilePlus2 size={15} />{/if}{L('Tester dans l’interface', 'Try it in the UI')}</a>
		</div>
		<CodeBlock code={code[sc][lang]} />
		{#if sc === 'video' || sc === 'link'}<p class="muted note">{L('Le liveness n’est possible qu’une fois le document lu (statut in_progress) : interrogez le dossier ou attendez le webhook avant l’étape 2. Les clients Python/JS le font pour vous.', 'Liveness is only possible once the document is read (in_progress): poll the case or wait for the webhook before step 2. The Python/JS clients do it for you.')}</p>{/if}
		<p class="muted note">{L('Statuts d’un dossier :', 'Case statuses:')} {#each statuses as s (s)}<code>{s}</code>{' '}{/each}</p>
		<p class="muted note">{L('La décision (valider / refuser) se prend dans votre tableau de bord, en comparant photos et vidéos. Les webhooks vous préviennent à chaque changement.', 'Decisions (approve / reject) are taken in your dashboard by comparing photos and videos. Webhooks notify you of each change.')}</p>
	</Card>

	<Card title={L('Pays et documents pris en charge', 'Supported countries and documents')} description={L('Utilisez la valeur « document_type » et le code pays dans vos appels. La liste en direct : GET /kyc/coverage.', 'Use the “document_type” value and country code in your calls. Live list: GET /kyc/coverage.')}>
		<div class="countries">
			{#each byCountry as [cc, rows] (cc)}
				<div class="c"><b>{cc}</b><ul>{#each rows as r (r.document_type)}<li><code>{r.document_type}</code> <small>{en ? r.label_en : r.label_fr}</small></li>{/each}</ul></div>
			{/each}
		</div>
		<p class="muted note">{L('Lecture automatique (OCR) dédiée : CNI du Cameroun. Pour les autres documents, l’image est enregistrée et le dossier passe en revue manuelle : vous comparez le visage, la pièce et la vidéo avant de valider.', 'Dedicated automatic reading (OCR): Cameroon ID card. For other documents the image is stored and the case goes to manual review: you compare the face, document and video before approving.')}</p>
	</Card>

	<Card title={L('Erreurs courantes', 'Common errors')}>
		<table><thead><tr><th>HTTP</th><th>code</th><th>{L('Signification', 'Meaning')}</th></tr></thead>
			<tbody>{#each errors as e (e[1])}<tr><td>{e[0]}</td><td><code>{e[1]}</code></td><td>{e[2]}</td></tr>{/each}</tbody></table>
	</Card>
</div>

<style lang="scss">
	.hero { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 0.8rem; }
	.cell { display: grid; gap: 0.35rem; align-content: start; padding: 0.9rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); small { color: var(--fg-muted); font-weight: 700; font-size: var(--fs-xs); } code { overflow-wrap: anywhere; font-size: var(--fs-xs); } .big { font-size: 1.8rem; line-height: 1; } }
	.flow { list-style: none; margin: 1rem 0; padding: 0; display: grid; gap: 0.5rem; li { display: flex; gap: 0.6rem; align-items: center; font-size: var(--fs-sm); } a { font-weight: 700; } }
	.dl { display: flex; gap: 0.6rem; align-items: center; flex-wrap: wrap; a { display: inline-flex; gap: 0.4rem; align-items: center; padding: 0.45rem 0.8rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); font-weight: 700; font-size: var(--fs-sm); text-decoration: none; } }
	.tabs { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.6rem; button { text-align: left; display: grid; gap: 0.2rem; padding: 0.8rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); color: var(--fg); cursor: pointer; small { color: var(--fg-muted); } em { font-style: normal; font-size: var(--fs-xs); color: var(--primary); font-weight: 700; } &.on { border-color: var(--primary); background: var(--primary-soft); } } }
	.langs { display: flex; gap: 0.4rem; margin: 1rem 0 0.6rem; flex-wrap: wrap; button { border: 1px solid var(--border-strong); background: var(--surface); color: var(--fg); padding: 0.35rem 0.8rem; border-radius: var(--radius-pill); font-weight: 700; font-size: var(--fs-sm); cursor: pointer; &.on { background: var(--primary); color: var(--primary-fg); border-color: var(--primary); } } .try { margin-left: auto; display: inline-flex; gap: 0.4rem; align-items: center; font-weight: 700; font-size: var(--fs-sm); } }
	.note { font-size: var(--fs-xs); margin-top: 0.7rem; code { margin-right: 0.2rem; } }
	.countries { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 0.7rem; .c { padding: 0.7rem 0.9rem; border: 1px solid var(--border); border-radius: var(--radius); b { font-size: var(--fs-lg); } ul { list-style: none; margin: 0.3rem 0 0; padding: 0; display: grid; gap: 0.2rem; font-size: var(--fs-xs); } small { color: var(--fg-muted); } } }
	table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); th { text-align: left; color: var(--fg-muted); font-size: var(--fs-xs); padding: 0.4rem 0.6rem; } td { padding: 0.5rem 0.6rem; border-top: 1px solid var(--border); } }
</style>
