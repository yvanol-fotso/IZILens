<script lang="ts">
	import { enhance } from '$app/forms';
	import { Check, Copy, ExternalLink, Link2, QrCode, ScanFace, Upload, Video } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';

	export interface EligibleCase {
		id: string;
		reference: string | null;
		ref?: string;
		status: string;
		created_at: string;
		document_type: string;
	}
	interface LinkResult {
		session_id: string;
		url: string;
		qr_svg?: string | null;
		expires_at: string;
		email_sent?: boolean;
	}
	interface VideoResult {
		status: string;
		liveness_status?: string | null;
		face_match_status?: string | null;
		similarity?: number | null;
		threshold?: number | null;
		reason?: string | null;
		selfie_image?: string | null;
	}

	let {
		cases = [],
		selected = '',
		fixedCase = '',
		initialMode = 'link',
		form
	}: {
		cases?: EligibleCase[];
		selected?: string;
		/** Dossier imposé (intégration dans la fiche de vérification) : plus de liste déroulante. */
		fixedCase?: string;
		initialMode?: string;
		form?: { link?: LinkResult; video?: VideoResult; caseId?: string; error?: string; mode?: string } | null;
	} = $props();

	const i18n = getI18n();
	const T = {
		fr: {
			title: 'Lancer une vérification faciale',
			intro: 'Choisissez le dossier (document déjà analysé), puis la méthode : un lien à envoyer à la personne, ou une vidéo déjà enregistrée.',
			case: 'Dossier',
			choose: 'Choisir un dossier…',
			noCase: 'Aucun dossier en attente de vérification faciale. Créez d’abord une vérification de document.',
			newCase: 'Nouvelle vérification',
			link: 'Par lien / QR code',
			video: 'Par vidéo',
			linkHint: 'La personne ouvre le lien sur son téléphone ou son ordinateur, se met de face puis tourne la tête à gauche et à droite.',
			email: 'E-mail de la personne (facultatif)',
			generate: 'Générer le lien',
			videoHint: 'La vidéo doit montrer la personne seule, de face, puis tournant la tête à gauche et à droite (5 à 15 s). MP4, MOV, WebM ; 80 Mo max.',
			video1: 'Vidéo (obligatoire)',
			video2: 'Seconde vidéo (facultative)',
			analyze: 'Analyser la vidéo',
			analyzing: 'Analyse en cours…',
			ready: 'Lien prêt — valable une seule fois',
			open: 'Ouvrir sur cet appareil',
			copy: 'Copier le lien',
			copied: 'Copié',
			localhost: 'Ce lien pointe vers localhost : un téléphone ne pourra pas l’ouvrir. Ouvrez le dashboard via l’adresse IP du PC en https puis régénérez.',
			result: 'Résultat',
			openCase: 'Ouvrir le dossier',
			liveness: 'Liveness',
			match: 'Comparaison avec le document',
			similarity: 'Similarité',
			st: { passed: 'Validé', failed: 'Échec', review: 'En revue', inconclusive: 'Non concluant', pending: 'En attente' } as Record<string, string>,
			reasons: {
				TURN_NOT_DETECTED: 'Rotation de la tête non détectée (photo ou image figée ?)',
				NO_FACE: 'Aucun visage détecté',
				MULTIPLE_FACES: 'Plusieurs visages',
				FACE_TOO_SMALL: 'Visage trop petit',
				NOT_FRONTAL: 'Aucune image de face',
				DIFFERENT_PERSON: 'Personnes différentes',
				NO_DOCUMENT_FACE: 'Pas de photo extraite du document',
				FACES_DIFFER: 'Visage différent du document',
				SIMILARITY_UNCERTAIN: 'Similarité dans la zone grise'
			} as Record<string, string>
		},
		en: {
			title: 'Start a face verification',
			intro: 'Pick the case (document already analyzed), then the method: a link to send to the person, or an already recorded video.',
			case: 'Case',
			choose: 'Choose a case…',
			noCase: 'No case is waiting for a face check. Create a document verification first.',
			newCase: 'New verification',
			link: 'By link / QR code',
			video: 'By video',
			linkHint: 'The person opens the link on their phone or computer, faces the camera, then turns their head left and right.',
			email: 'Person’s email (optional)',
			generate: 'Generate link',
			videoHint: 'The video must show the person alone, facing the camera, then turning their head left and right (5–15 s). MP4, MOV, WebM; 80 MB max.',
			video1: 'Video (required)',
			video2: 'Second video (optional)',
			analyze: 'Analyze video',
			analyzing: 'Analyzing…',
			ready: 'Link ready — single use',
			open: 'Open on this device',
			copy: 'Copy link',
			copied: 'Copied',
			localhost: 'This link points to localhost: a phone cannot open it. Open the dashboard through the PC’s IP over https, then regenerate.',
			result: 'Result',
			openCase: 'Open case',
			liveness: 'Liveness',
			match: 'Match with document',
			similarity: 'Similarity',
			st: { passed: 'Passed', failed: 'Failed', review: 'In review', inconclusive: 'Inconclusive', pending: 'Pending' } as Record<string, string>,
			reasons: {
				TURN_NOT_DETECTED: 'Head turn not detected (photo or still image?)',
				NO_FACE: 'No face detected',
				MULTIPLE_FACES: 'Several faces',
				FACE_TOO_SMALL: 'Face too small',
				NOT_FRONTAL: 'No frontal image',
				DIFFERENT_PERSON: 'Different people',
				NO_DOCUMENT_FACE: 'No photo extracted from the document',
				FACES_DIFFER: 'Face differs from the document',
				SIMILARITY_UNCERTAIN: 'Similarity in the grey zone'
			} as Record<string, string>
		}
	};
	const tx = $derived(T[i18n.locale === 'en' ? 'en' : 'fr']);

	let caseId = $state(fixedCase || selected || form?.caseId || '');
	let mode = $state<'link' | 'video'>(form?.mode === 'video' || (!form?.mode && initialMode === 'video') ? 'video' : 'link');
	let busy = $state(false);
	let copied = $state(false);
	const label = (c: EligibleCase) => `${c.ref ?? c.reference ?? '—'} · ${new Date(c.created_at).toLocaleDateString(i18n.locale === 'en' ? 'en-GB' : 'fr-FR')}`;
	const tone = (s?: string | null) => (s === 'passed' ? 'ok' : s === 'failed' ? 'ko' : s ? 'warn' : '');

	/** Ajoute le retour automatique vers le dossier quand la personne ouvre le lien sur cet appareil. */
	function withReturn(url: string): string {
		const id = form?.caseId ?? caseId;
		return id ? `${url}${url.includes('?') ? '&' : '?'}return=${encodeURIComponent('/app/verifications/' + id)}` : url;
	}
	async function copyLink(url: string) {
		try {
			await navigator.clipboard.writeText(url);
		} catch {
			const area = document.createElement('textarea');
			area.value = url;
			document.body.appendChild(area);
			area.select();
			document.execCommand('copy');
			area.remove();
		}
		copied = true;
		setTimeout(() => (copied = false), 1500);
	}
	const submit = () => {
		busy = true;
		return async ({ update }: { update: (o?: { reset?: boolean }) => Promise<void> }) => {
			await update({ reset: false });
			busy = false;
		};
	};
</script>

<section class="card">
	<header>
		<span class="ic"><ScanFace size={20} /></span>
		<div>
			<h2>{tx.title}</h2>
			<p class="muted">{tx.intro}</p>
		</div>
	</header>

	{#if !fixedCase && !cases.length}
		<p class="empty">{tx.noCase} <a href="/app/verifications/new">{tx.newCase} →</a></p>
	{:else}
		{#if !fixedCase}
			<label class="field">
				<span>{tx.case}</span>
				<select bind:value={caseId}>
					<option value="">{tx.choose}</option>
					{#each cases as c (c.id)}<option value={c.id}>{label(c)}</option>{/each}
				</select>
			</label>
		{/if}

		<div class="tabs" role="tablist">
			<button type="button" role="tab" aria-selected={mode === 'link'} class:on={mode === 'link'} onclick={() => (mode = 'link')}><QrCode size={16} />{tx.link}</button>
			<button type="button" role="tab" aria-selected={mode === 'video'} class:on={mode === 'video'} onclick={() => (mode = 'video')}><Video size={16} />{tx.video}</button>
		</div>

		{#if mode === 'link'}
			<form method="POST" action="?/link" class="grid" use:enhance={submit}>
				<input type="hidden" name="case_id" value={caseId} />
				<p class="muted small">{tx.linkHint}</p>
				<label class="field"><span>{tx.email}</span><input type="email" name="email" autocomplete="off" placeholder="nom@exemple.com" /></label>
				<button class="btn primary" type="submit" disabled={!caseId || busy}><Link2 size={16} />{tx.generate}</button>
			</form>
		{:else}
			<form method="POST" action="?/video" enctype="multipart/form-data" class="grid" use:enhance={submit}>
				<input type="hidden" name="case_id" value={caseId} />
				<p class="muted small">{tx.videoHint}</p>
				<label class="field"><span>{tx.video1}</span><input type="file" name="video" accept="video/*" required /></label>
				<label class="field"><span>{tx.video2}</span><input type="file" name="video_2" accept="video/*" /></label>
				<button class="btn primary" type="submit" disabled={!caseId || busy}><Upload size={16} />{busy ? tx.analyzing : tx.analyze}</button>
			</form>
		{/if}
	{/if}

	{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}

	{#if form?.link}
		<div class="link">
			{#if form.link.qr_svg}<div class="qr">{@html form.link.qr_svg}</div>{/if}
			<div class="lk">
				<b>{tx.ready}</b>
				<code>{withReturn(form.link.url)}</code>
				{#if /\/\/(localhost|127\.0\.0\.1)[:/]/.test(form.link.url)}<p class="hint">{tx.localhost}</p>{/if}
				<div class="row">
					<a class="btn primary" href={withReturn(form.link.url)} target="_blank" rel="noopener"><ExternalLink size={16} />{tx.open}</a>
					<button type="button" class="btn" onclick={() => copyLink(withReturn(form!.link!.url))}>{#if copied}<Check size={16} />{tx.copied}{:else}<Copy size={16} />{tx.copy}{/if}</button>
					{#if form.caseId}<a class="btn" href="/app/verifications/{form.caseId}">{tx.openCase}</a>{/if}
				</div>
			</div>
		</div>
	{/if}

	{#if form?.video}
		<div class="result">
			{#if form.video.selfie_image}<img src={form.video.selfie_image} alt="" />{/if}
			<dl>
				<div><dt>{tx.result}</dt><dd><span class="pill {tone(form.video.status)}">{tx.st[form.video.status] ?? form.video.status}</span></dd></div>
				<div><dt>{tx.liveness}</dt><dd><span class="pill {tone(form.video.liveness_status)}">{tx.st[form.video.liveness_status ?? ''] ?? '—'}</span></dd></div>
				<div><dt>{tx.match}</dt><dd><span class="pill {tone(form.video.face_match_status)}">{tx.st[form.video.face_match_status ?? ''] ?? '—'}</span></dd></div>
				<div><dt>{tx.similarity}</dt><dd>{form.video.similarity != null ? `${Math.round(form.video.similarity * 100)} %` : '—'}</dd></div>
				{#if form.video.reason}<div><dt></dt><dd><small>{tx.reasons[form.video.reason] ?? form.video.reason}</small></dd></div>{/if}
			</dl>
			{#if form.caseId}<a class="btn" href="/app/verifications/{form.caseId}">{tx.openCase}</a>{/if}
		</div>
	{/if}
</section>

<style lang="scss">
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.3rem; display: grid; gap: 1rem; box-shadow: var(--shadow-sm); margin-bottom: 1.2rem; }
	header { display: flex; gap: 0.85rem; h2 { font-size: var(--fs-lg); } p { font-size: var(--fs-sm); margin-top: 0.2rem; } }
	.ic { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 11px; background: var(--primary-soft); color: var(--primary); flex-shrink: 0; }
	.field { display: grid; gap: 0.3rem; font-size: var(--fs-sm); font-weight: 700;
		select, input[type='email'] { height: 42px; padding: 0 0.8rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; font-weight: 400; }
		input[type='file'] { font-weight: 400; font-size: var(--fs-sm); padding: 0.5rem; border: 1px dashed var(--border-strong); border-radius: var(--radius-sm); }
	}
	.tabs { display: inline-flex; gap: 0.3rem; background: var(--surface-2); padding: 0.25rem; border-radius: var(--radius); width: fit-content;
		button { display: inline-flex; align-items: center; gap: 0.4rem; border: 0; background: transparent; padding: 0.5rem 0.9rem; border-radius: var(--radius-sm); font-weight: 700; font-size: var(--fs-sm); color: var(--fg-muted);
			&.on { background: var(--surface); color: var(--fg); box-shadow: var(--shadow-sm); }
		}
	}
	.grid { display: grid; gap: 0.8rem; max-width: 560px; }
	.small { font-size: var(--fs-sm); }
	.empty { font-size: var(--fs-sm); color: var(--fg-muted); a { font-weight: 700; } }
	.btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem; height: 40px; padding: 0 1rem; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface); color: var(--fg); font-weight: 700; font-size: var(--fs-sm); text-decoration: none; width: fit-content;
		&.primary { background: var(--primary); border-color: var(--primary); color: var(--primary-fg); }
		&:disabled { opacity: 0.55; cursor: not-allowed; }
	}
	.link { display: flex; gap: 1.2rem; padding: 1rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); flex-wrap: wrap;
		.qr { width: 190px; height: 190px; background: #fff; border-radius: var(--radius-sm); padding: 0.4rem; :global(svg) { width: 100%; height: 100%; } }
		.lk { display: grid; gap: 0.5rem; flex: 1; min-width: 240px; align-content: start; }
		code { font-size: 0.75rem; word-break: break-all; background: var(--surface); border: 1px solid var(--border); padding: 0.45rem 0.6rem; border-radius: var(--radius-xs); }
		.row { display: flex; gap: 0.5rem; flex-wrap: wrap; }
	}
	.hint { font-size: var(--fs-xs); color: var(--warning); background: var(--warning-bg); padding: 0.5rem 0.65rem; border-radius: var(--radius-xs); }
	.result { display: flex; gap: 1.2rem; align-items: flex-start; flex-wrap: wrap; padding: 1rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2);
		img { width: 110px; aspect-ratio: 3/4; object-fit: cover; border-radius: var(--radius-sm); }
		dl { margin: 0; display: grid; gap: 0.5rem; font-size: var(--fs-sm); flex: 1; min-width: 240px; div { display: grid; grid-template-columns: 200px 1fr; gap: 0.5rem; } dt { color: var(--fg-muted); } dd { margin: 0; } }
	}
	.pill { display: inline-block; font-size: var(--fs-xs); font-weight: 700; padding: 0.15rem 0.6rem; border-radius: var(--radius-pill); background: var(--surface-3); color: var(--fg-muted);
		&.ok { background: var(--success-bg); color: var(--success); } &.ko { background: var(--danger-bg); color: var(--danger); } &.warn { background: var(--warning-bg); color: var(--warning); }
	}
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); }
</style>
