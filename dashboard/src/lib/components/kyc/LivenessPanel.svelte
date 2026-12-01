<script lang="ts">
	import { enhance } from '$app/forms';
	import { Check, Copy, ExternalLink, ScanFace } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { kycText } from './kycText';

	export interface LivenessSummary {
		id: string;
		status: string;
		created_at: string;
		expires_at: string;
		completed_at?: string | null;
		submissions: number;
		max_submissions: number;
		sent_by_email?: boolean;
		liveness_status?: string | null;
		face_match_status?: string | null;
		similarity?: number | null;
		threshold?: number | null;
		reason?: string | null;
		selfie_image?: string | null;
	}
	export interface LivenessLink {
		session_id: string;
		url: string;
		qr_svg?: string | null;
		expires_at: string;
		email_sent?: boolean;
	}

	let {
		session,
		link,
		error,
		canStart,
		required,
		portraitImage,
		caseId
	}: {
		session?: LivenessSummary | null;
		link?: LivenessLink | null;
		error?: string | null;
		canStart: boolean;
		required: boolean;
		portraitImage?: string | null;
		caseId?: string;
	} = $props();

	const i18n = getI18n();
	const tx = $derived(kycText(i18n.locale));
	let sending = $state(false);
	let copied = $state(false);
	// Le lien affiché correspond-il encore à la session courante ?
	const activeLink = $derived(link && (!session || session.id === link.session_id) && session?.status !== 'passed' ? link : null);

	const time = (iso?: string | null) =>
		iso ? new Date(iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`).toLocaleTimeString(i18n.locale === 'en' ? 'en-GB' : 'fr-FR', { hour: '2-digit', minute: '2-digit' }) : '—';
	const tone = (s?: string | null) => (s === 'passed' ? 'ok' : s === 'failed' ? 'ko' : s === 'pending' ? 'info' : 'warn');

	async function copyLink() {
		if (!activeLink) return;
		try {
			await navigator.clipboard.writeText(activeLink.url);
			copied = true;
			setTimeout(() => (copied = false), 1500);
		} catch {
			/* presse-papiers indisponible */
		}
	}
</script>

<section class="card">
	<header>
		<span class="ic"><ScanFace size={20} /></span>
		<div>
			<h2>{tx.liveness}</h2>
			<p class="muted">{required && !session ? tx.livenessRequired : tx.livenessIntro}</p>
		</div>
	</header>

	{#if session && session.status !== 'pending' && session.status !== 'cancelled'}
		<div class="result">
			<div class="faces">
				<figure>
					{#if portraitImage}<img src={portraitImage} alt={tx.portrait} />{:else}<div class="ph"></div>{/if}
					<figcaption>{tx.portrait}</figcaption>
				</figure>
				<figure>
					{#if session.selfie_image}<img src={session.selfie_image} alt={tx.selfie} />{:else}<div class="ph"></div>{/if}
					<figcaption>{tx.selfie}</figcaption>
				</figure>
			</div>
			<dl>
				<div><dt>{tx.lastSession}</dt><dd><span class="pill {tone(session.status)}">{tx.st[session.status] ?? session.status}</span></dd></div>
				<div><dt>{tx.livenessResult}</dt><dd><span class="pill {tone(session.liveness_status)}">{tx.st[session.liveness_status ?? ''] ?? '—'}</span></dd></div>
				<div><dt>{tx.faceMatchResult}</dt><dd><span class="pill {tone(session.face_match_status)}">{tx.st[session.face_match_status ?? ''] ?? '—'}</span></dd></div>
				<div>
					<dt>{tx.similarity}</dt>
					<dd>
						<b>{session.similarity != null ? `${Math.round(session.similarity * 100)} %` : '—'}</b>
						{#if session.threshold != null}<small>({tx.threshold} {Math.round(session.threshold * 100)} %)</small>{/if}
					</dd>
				</div>
				{#if session.reason}<div><dt></dt><dd><small>{tx.reasons[session.reason] ?? session.reason}</small></dd></div>{/if}
				<div><dt>{tx.tries}</dt><dd>{session.submissions} / {session.max_submissions}</dd></div>
			</dl>
		</div>
	{/if}

	{#if activeLink}
		<div class="link">
			{#if activeLink.qr_svg}<div class="qr">{@html activeLink.qr_svg}</div>{/if}
			<div class="lk">
				<b>{tx.linkReady}</b>
				<p class="muted">{tx.linkOnce}</p>
				<code>{activeLink.url}</code>
				{#if /\/\/(localhost|127\.0\.0\.1)[:/]/.test(activeLink.url)}<p class="hint">{tx.localhostLink}</p>{/if}
				<div class="row">
					<a class="btn primary" href={activeLink.url} target="_blank" rel="noopener"><ExternalLink size={16} />{tx.openHere}</a>
					<button type="button" class="btn" onclick={copyLink}>{#if copied}<Check size={16} />{tx.copied}{:else}<Copy size={16} />{tx.copyLink}{/if}</button>
				</div>
				<small class="muted">{tx.expiresAt} {time(activeLink.expires_at)}{#if activeLink.email_sent} · {tx.emailSent}{/if}</small>
				<p class="wait"><span class="spin"></span>{tx.waiting}</p>
			</div>
		</div>
	{:else if session?.status === 'pending'}
		<p class="wait"><span class="spin"></span>{tx.waiting} <small>({tx.expiresAt} {time(session.expires_at)})</small></p>
	{/if}

	{#if canStart}
		<form
			method="POST"
			action="?/liveness"
			class="start"
			use:enhance={() => {
				sending = true;
				return async ({ update }) => {
					await update({ reset: false, invalidateAll: true });
					sending = false;
				};
			}}
		>
			<label>
				<span>{tx.emailOptional}</span>
				<input type="email" name="email" autocomplete="off" placeholder="nom@exemple.com" />
				<small class="muted">{tx.emailHint}</small>
			</label>
			<button type="submit" class="btn primary" disabled={sending}>
				<ScanFace size={16} />{session || activeLink ? tx.regenerate : tx.generate}
			</button>
		</form>
		{#if caseId}<p class="small"><a href="/app/liveness?case={caseId}">{i18n.locale === 'en' ? 'Or upload a video of the person →' : 'Ou déposer une vidéo de la personne →'}</a></p>{/if}
	{:else if !session}
		<p class="muted small">{tx.notAvailable}</p>
	{/if}

	{#if error}<p class="err" role="alert">{error}</p>{/if}
</section>

<style lang="scss">
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.4rem; display: grid; gap: 1.2rem; box-shadow: var(--shadow-sm); }
	header { display: flex; gap: 0.85rem; align-items: flex-start; h2 { font-size: var(--fs-lg); } p { font-size: var(--fs-sm); margin-top: 0.25rem; } }
	.ic { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 11px; background: var(--primary-soft); color: var(--primary); flex-shrink: 0; }
	.result { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 1.4rem; align-items: start; @media (max-width: 720px) { grid-template-columns: 1fr; } }
	.faces { display: flex; gap: 0.7rem;
		figure { margin: 0; display: grid; gap: 0.35rem; text-align: center; font-size: var(--fs-xs); color: var(--fg-muted); }
		img, .ph { width: 120px; aspect-ratio: 3 / 4; object-fit: cover; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--surface-2); }
	}
	dl { margin: 0; display: grid; gap: 0.55rem; font-size: var(--fs-sm);
		div { display: grid; grid-template-columns: 180px 1fr; gap: 0.5rem; align-items: center; }
		dt { color: var(--fg-muted); }
		dd { margin: 0; small { color: var(--fg-muted); margin-left: 0.3rem; } }
	}
	.pill { display: inline-block; font-size: var(--fs-xs); font-weight: 700; padding: 0.15rem 0.6rem; border-radius: var(--radius-pill); background: var(--surface-3); color: var(--fg-muted);
		&.ok { background: var(--success-bg); color: var(--success); } &.ko { background: var(--danger-bg); color: var(--danger); }
		&.warn { background: var(--warning-bg); color: var(--warning); } &.info { background: var(--info-bg); color: var(--info); }
	}
	.link { display: flex; gap: 1.2rem; padding: 1rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); flex-wrap: wrap;
		.qr { width: 180px; height: 180px; flex-shrink: 0; background: #fff; border-radius: var(--radius-sm); padding: 0.4rem; :global(svg) { width: 100%; height: 100%; } }
		.lk { display: grid; gap: 0.45rem; flex: 1; min-width: 240px; align-content: start; p { font-size: var(--fs-sm); } }
		code { font-size: 0.75rem; word-break: break-all; background: var(--surface); border: 1px solid var(--border); padding: 0.45rem 0.6rem; border-radius: var(--radius-xs); }
		.row { display: flex; gap: 0.5rem; flex-wrap: wrap; }
	}
	.start { display: flex; gap: 0.8rem; align-items: flex-end; flex-wrap: wrap;
		label { display: grid; gap: 0.3rem; flex: 1; min-width: 220px; font-size: var(--fs-sm); font-weight: 700; small { font-weight: 400; font-size: var(--fs-xs); } }
		input { height: 42px; padding: 0 0.8rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); font-weight: 400; }
		button { margin-bottom: 1.35rem; }
	}
	.btn { display: inline-flex; align-items: center; gap: 0.4rem; height: 40px; padding: 0 1rem; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); background: var(--surface); color: var(--fg); font-weight: 700; font-size: var(--fs-sm); text-decoration: none;
		&:hover { text-decoration: none; background: var(--surface-3); }
		&.primary { background: var(--primary); border-color: var(--primary); color: var(--primary-fg); &:hover { background: var(--primary-hover); } }
		&:disabled { opacity: 0.6; cursor: wait; }
	}
	.wait { display: flex; align-items: center; gap: 0.5rem; font-size: var(--fs-sm); color: var(--info); font-weight: 600; small { color: var(--fg-muted); font-weight: 400; } }
	.spin { width: 14px; height: 14px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: spin 0.8s linear infinite; }
	@keyframes spin { to { transform: rotate(360deg); } }
	.small { font-size: var(--fs-sm); }
	.hint { font-size: var(--fs-xs); color: var(--warning); background: var(--warning-bg); padding: 0.5rem 0.65rem; border-radius: var(--radius-xs); }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); }
</style>
