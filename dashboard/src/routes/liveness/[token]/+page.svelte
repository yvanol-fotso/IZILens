<script lang="ts">
	import { onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { Camera, CircleCheck, CircleX, RotateCcw, ShieldCheck } from '@lucide/svelte';
	import { Logo } from '$lib/components/shared';

	let { data } = $props();

	type Phase = 'intro' | 'capturing' | 'sending' | 'retry' | 'done' | 'error';
	interface SubmitResult {
		status: string;
		final: boolean;
		reason: string | null;
		message: string;
		submissions_left: number;
	}

	const T = {
		fr: {
			title: 'Vérification de votre visage',
			intro: 'Dernière étape : nous vérifions que vous êtes bien la personne du document. Cela prend moins d’une minute.',
			tips: ['Placez-vous dans un endroit bien éclairé.', 'Retirez lunettes de soleil, casquette ou masque.', 'Soyez seul(e) devant la caméra.', 'Suivez les consignes : de face, puis tournez la tête.'],
			start: 'Activer la caméra et commencer',
			privacy: 'Vos images sont chiffrées et servent uniquement à cette vérification.',
			steps: { center: 'Regardez la caméra, de face', left: 'Tournez la tête vers VOTRE GAUCHE', right: 'Tournez la tête vers VOTRE DROITE' } as Record<string, string>,
			hold: 'Ne bougez plus…',
			sending: 'Analyse en cours…',
			retry: 'Réessayer',
			left: 'essai(s) restant(s)',
			done: 'Vous pouvez fermer cette page.',
			camDenied: 'Accès à la caméra refusé. Autorisez la caméra dans votre navigateur puis rechargez la page.',
			insecure: 'La caméra exige une connexion sécurisée (https). Ouvrez le lien reçu tel quel, ou contactez l’organisation.',
			noCamera: 'Aucune caméra détectée sur cet appareil. Ouvrez le lien sur un téléphone.',
			invalid: 'Ce lien est invalide ou a déjà été utilisé.',
			unavailable: 'Service momentanément indisponible. Réessayez dans quelques minutes.',
			closed: { passed: 'Vérification déjà terminée.', failed: 'Ce lien n’est plus actif.', review: 'Vérification déjà terminée.', expired: 'Ce lien a expiré. Demandez-en un nouveau.', cancelled: 'Ce lien a été remplacé par un plus récent.' } as Record<string, string>,
			step: 'Étape'
		},
		en: {
			title: 'Face verification',
			intro: 'Last step: we check that you are the person on the document. It takes less than a minute.',
			tips: ['Stand in a well-lit place.', 'Remove sunglasses, cap or mask.', 'Be alone in front of the camera.', 'Follow the prompts: face the camera, then turn your head.'],
			start: 'Enable camera and start',
			privacy: 'Your images are encrypted and used only for this verification.',
			steps: { center: 'Look at the camera, straight on', left: 'Turn your head to YOUR LEFT', right: 'Turn your head to YOUR RIGHT' } as Record<string, string>,
			hold: 'Hold still…',
			sending: 'Analyzing…',
			retry: 'Try again',
			left: 'try(ies) left',
			done: 'You can close this page.',
			camDenied: 'Camera access denied. Allow the camera in your browser and reload the page.',
			insecure: 'The camera requires a secure connection (https). Open the link exactly as received, or contact the organization.',
			noCamera: 'No camera found on this device. Open the link on a phone.',
			invalid: 'This link is invalid or has already been used.',
			unavailable: 'Service temporarily unavailable. Please try again in a few minutes.',
			closed: { passed: 'Verification already completed.', failed: 'This link is no longer active.', review: 'Verification already completed.', expired: 'This link has expired. Ask for a new one.', cancelled: 'This link was replaced by a newer one.' } as Record<string, string>,
			step: 'Step'
		}
	};

	const lang = $derived(data.view?.language === 'en' ? 'en' : 'fr');
	const tx = $derived(T[lang]);
	const challenge = $derived(data.view?.challenge ?? ['center', 'left', 'right']);

	let phase = $state<Phase>('intro');
	let message = $state<string | null>(null);
	let stepIndex = $state(0);
	let countdown = $state(0);
	let flash = $state(false);
	let left = $state(data.view?.submissions_left ?? 0);
	let result = $state<SubmitResult | null>(null);
	let video = $state<HTMLVideoElement | null>(null);
	let stream: MediaStream | null = null;
	let cancelled = false;

	const initialError = $derived.by(() => {
		if (data.error === 'invalid') return tx.invalid;
		if (data.error) return tx.unavailable;
		if (data.view && !data.view.can_submit) return data.view.message ?? tx.closed[data.view.status] ?? tx.invalid;
		return null;
	});

	const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

	async function openCamera(): Promise<boolean> {
		if (typeof window !== 'undefined' && !window.isSecureContext) {
			message = tx.insecure;
			return false;
		}
		if (!navigator.mediaDevices?.getUserMedia) {
			message = tx.noCamera;
			return false;
		}
		try {
			stream = await navigator.mediaDevices.getUserMedia({
				video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } },
				audio: false
			});
		} catch (e) {
			const name = (e as DOMException)?.name;
			message = name === 'NotFoundError' || name === 'OverconstrainedError' ? tx.noCamera : tx.camDenied;
			return false;
		}
		phase = 'capturing';
		await Promise.resolve();
		await sleep(50);
		if (video) {
			video.srcObject = stream;
			await video.play().catch(() => {});
		}
		await sleep(800); // laisse l'exposition automatique se stabiliser
		return true;
	}

	/**
	 * Capture SANS effet miroir : le serveur interprète gauche/droite sur l'image brute de la caméra.
	 * Réduite à 960 px de grand côté (suffisant pour la détection, envoi rapide en 4G).
	 */
	const MAX_SIDE = 960;
	function capture(): string {
		const v = video!;
		const scale = Math.min(1, MAX_SIDE / Math.max(v.videoWidth, v.videoHeight));
		const canvas = document.createElement('canvas');
		canvas.width = Math.round(v.videoWidth * scale);
		canvas.height = Math.round(v.videoHeight * scale);
		canvas.getContext('2d')!.drawImage(v, 0, 0, canvas.width, canvas.height);
		const url = canvas.toDataURL('image/jpeg', 0.85);
		if (!url.startsWith('data:image/jpeg')) throw new Error('capture');
		return url;
	}

	async function run() {
		message = null;
		result = null;
		if (!stream && !(await openCamera())) {
			phase = 'error';
			return;
		}
		phase = 'capturing';
		const frames: string[] = [];
		for (let i = 0; i < challenge.length; i++) {
			if (cancelled) return;
			stepIndex = i;
			for (countdown = challenge[i] === 'center' ? 3 : 4; countdown > 0; countdown--) await sleep(800);
			flash = true;
			frames.push(capture());
			await sleep(180);
			flash = false;
			await sleep(250);
		}
		stop(); // toutes les captures sont prises : on éteint la caméra tout de suite
		phase = 'sending';
		const abort = new AbortController();
		const timer = setTimeout(() => abort.abort(), 90_000);
		try {
			// JSON (et non multipart) : pas de blocage CSRF de SvelteKit derrière un tunnel https.
			const res = await fetch(`/liveness/${encodeURIComponent(data.token)}/submit`, {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({ frames }),
				signal: abort.signal
			});
			const payload = await res.json().catch(() => ({}));
			if (!res.ok) {
				message = payload?.message ?? tx.unavailable;
				phase = 'error';
				return;
			}
			result = payload as SubmitResult;
			left = result.submissions_left;
			if (result.final) {
				phase = 'done';
				void backToSpace();
			} else {
				phase = 'retry';
			}
		} catch {
			message = tx.unavailable;
			phase = 'error';
		} finally {
			clearTimeout(timer);
		}
	}

	/** Chemin interne uniquement (pas d'URL externe) : jamais de redirection ouverte. */
	function safeReturn(): string | null {
		const r = page.url.searchParams.get('return');
		return r && r.startsWith('/') && !r.startsWith('//') && !r.includes('\\') ? r : null;
	}

	/** Capture terminée : si la personne est connectée, on la ramène dans son espace ; sinon l'écran de fin reste affiché. */
	async function backToSpace() {
		await sleep(2500);
		if (cancelled) return;
		try {
			const res = await fetch('/api/auth/session', { headers: { accept: 'application/json' } });
			const body = res.ok ? await res.json() : null;
			if (!body?.user) return;
			const target = new URL(safeReturn() ?? '/app', location.origin);
			target.searchParams.set('face', result?.status ?? 'done'); // affiche la confirmation à l'arrivée
			await goto(target.pathname + target.search);
		} catch {
			/* écran de fin conservé */
		}
	}

	function stop() {
		stream?.getTracks().forEach((t) => t.stop());
		stream = null;
	}
	onDestroy(() => {
		cancelled = true;
		stop();
	});
</script>

<svelte:head>
	<title>{tx.title} · IZI LENS</title>
	<meta name="robots" content="noindex, nofollow" />
</svelte:head>

<main id="main" class="page">
	<div class="box">
		<Logo tone="light" size={36} />

		{#if initialError}
			<div class="state ko"><CircleX size={44} /><p>{initialError}</p></div>
		{:else if phase === 'intro' || (phase === 'error' && !stream)}
			<h1>{tx.title}</h1>
			<p class="lead">{tx.intro}</p>
			<ul class="tips">{#each tx.tips as tip}<li>{tip}</li>{/each}</ul>
			{#if message}<p class="err" role="alert">{message}</p>{/if}
			<button type="button" class="btn" onclick={run}><Camera size={18} />{tx.start}</button>
			<p class="privacy"><ShieldCheck size={15} />{tx.privacy}</p>
		{:else if phase === 'done' && result}
			<div class="state" class:ok={result.status === 'passed'}>
				{#if result.status === 'passed'}<CircleCheck size={48} />{:else}<ShieldCheck size={48} />{/if}
				<p><b>{result.message}</b></p>
				<small>{tx.done}</small>
			</div>
		{:else}
			<div class="stage">
				<!-- svelte-ignore a11y_media_has_caption -->
				<video bind:this={video} playsinline muted autoplay class:flash></video>
				<div class="mask" class:turn={challenge[stepIndex] !== 'center'}></div>
				{#if phase === 'capturing'}
					<div class="prompt">
						<small>{tx.step} {stepIndex + 1}/{challenge.length}</small>
						<b>{tx.steps[challenge[stepIndex]]}</b>
						<span class="arrow {challenge[stepIndex]}"></span>
						{#if countdown > 0}<em>{countdown}</em>{:else}<em class="hold">{tx.hold}</em>{/if}
					</div>
				{:else if phase === 'sending'}
					<div class="prompt"><span class="spin"></span><b>{tx.sending}</b></div>
				{/if}
			</div>
			<ol class="dots">{#each challenge as s, i}<li class:on={i < stepIndex || phase !== 'capturing'} class:cur={i === stepIndex && phase === 'capturing'}>{tx.steps[s].split(',')[0]}</li>{/each}</ol>
			{#if phase === 'retry' && result}
				<p class="err" role="alert">{result.message}</p>
				<button type="button" class="btn" onclick={run}><RotateCcw size={18} />{tx.retry} · {left} {tx.left}</button>
			{:else if phase === 'error'}
				<p class="err" role="alert">{message}</p>
				{#if left > 0}<button type="button" class="btn" onclick={run}><RotateCcw size={18} />{tx.retry}</button>{/if}
			{/if}
		{/if}
	</div>
</main>

<style lang="scss">
	.page { min-height: 100dvh; display: grid; place-items: center; padding: 1.25rem 1rem; background: radial-gradient(circle at 50% 0%, var(--brand-navy-3), var(--brand-navy) 60%); color: #fff; }
	.box { width: min(100%, 520px); display: grid; gap: 1.1rem; justify-items: center; text-align: center; }
	h1 { font-size: var(--fs-2xl); }
	.lead { color: #c7d7ee; }
	.tips { display: grid; gap: 0.45rem; text-align: left; width: 100%; padding: 1rem 1.2rem; background: rgb(255 255 255 / 0.06); border-radius: var(--radius); font-size: var(--fs-sm);
		li { padding-left: 1.3rem; position: relative; &::before { content: '✓'; position: absolute; left: 0; color: var(--brand-cyan); font-weight: 800; } }
	}
	.btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem; width: 100%; height: 52px; border: 0; border-radius: var(--radius); background: var(--cta); color: var(--cta-fg); font-weight: 800; font-size: var(--fs-md); &:hover { background: var(--cta-hover); } }
	.privacy { display: flex; align-items: center; gap: 0.35rem; font-size: var(--fs-xs); color: #9fb6d6; }
	.err { width: 100%; background: rgb(255 84 112 / 0.15); color: #ffb3c0; padding: 0.75rem 1rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); }
	.stage { position: relative; width: 100%; aspect-ratio: 3 / 4; border-radius: var(--radius-lg); overflow: hidden; background: #000; box-shadow: 0 20px 50px rgb(0 0 0 / 0.4);
		video { width: 100%; height: 100%; object-fit: cover; transform: scaleX(-1); transition: filter 0.15s; &.flash { filter: brightness(1.8); } }
	}
	/* Ovale-guide : la zone hors du cadre est assombrie */
	.mask { position: absolute; inset: 0; pointer-events: none;
		&::before { content: ''; position: absolute; left: 50%; top: 44%; width: 62%; height: 58%; transform: translate(-50%, -50%); border-radius: 50%; box-shadow: 0 0 0 999px rgb(3 12 26 / 0.55); border: 3px solid var(--brand-cyan); transition: border-color 0.3s; }
		&.turn::before { border-color: var(--accent-orange); }
	}
	.prompt { position: absolute; left: 0; right: 0; bottom: 0; display: grid; gap: 0.2rem; justify-items: center; padding: 1rem 1rem 1.2rem; background: linear-gradient(transparent, rgb(3 12 26 / 0.9));
		small { color: #9fb6d6; font-size: var(--fs-xs); }
		b { font-size: var(--fs-lg); }
		em { font-style: normal; font-size: 2rem; font-weight: 800; color: var(--brand-cyan); line-height: 1; &.hold { font-size: var(--fs-sm); } }
	}
	/* Flèche dans le repère de l'aperçu miroir : « votre gauche » apparaît à gauche de l'écran */
	.arrow { width: 0; height: 0; &.left { border: 12px solid transparent; border-right: 18px solid var(--accent-orange); margin-right: 30px; } &.right { border: 12px solid transparent; border-left: 18px solid var(--accent-orange); margin-left: 30px; } }
	.dots { display: flex; gap: 0.4rem; width: 100%; list-style: none; padding: 0; margin: 0;
		li { flex: 1; font-size: 0.7rem; color: #7f97b8; padding-top: 0.45rem; border-top: 3px solid rgb(255 255 255 / 0.15); &.on { border-color: var(--accent-mint); color: #c7d7ee; } &.cur { border-color: var(--brand-cyan); color: #fff; } }
	}
	.state { display: grid; gap: 0.7rem; justify-items: center; padding: 2rem 1rem; color: #c7d7ee; &.ok { color: var(--accent-mint); } &.ko { color: #ffb3c0; } p { color: #fff; } }
	.spin { width: 28px; height: 28px; border: 3px solid var(--brand-cyan); border-right-color: transparent; border-radius: 50%; animation: spin 0.8s linear infinite; }
	@keyframes spin { to { transform: rotate(360deg); } }
</style>
