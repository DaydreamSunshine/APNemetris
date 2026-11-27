<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import favicon from '#lib/assets/favicon.svg';
	import { apiGet } from '#lib/api/client.ts';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import { hauptnavigation, istAktiv } from '#lib/navigation.ts';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	let backend = $state<'pruefung' | 'erreichbar' | 'nicht_erreichbar'>('pruefung');

	onMount(async () => {
		try {
			const status = await apiGet('/api/status');
			backend = status.datenbank_erreichbar ? 'erreichbar' : 'nicht_erreichbar';
		} catch {
			backend = 'nicht_erreichbar';
		}
	});
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<div class="app">
	<header class="app-bar">
		<a class="marke" href={resolve('/')}>
			<span class="markenzeichen" aria-hidden="true"></span>
			Schraubprozessdaten
		</a>
		<div class="app-bar-rechts">
			<a class="nebenlink" href={resolve('/regelwerk')}>Regelwerk</a>
			<a class="nebenlink" href={resolve('/bausteine')}>Bausteine</a>
			{#if backend === 'erreichbar'}
				<StatusPill stufe="normal" text="Backend verbunden" />
			{:else if backend === 'nicht_erreichbar'}
				<StatusPill stufe="kritisch" text="Backend nicht erreichbar" />
			{:else}
				<StatusPill stufe="unbekannt" text="Backend wird geprüft" />
			{/if}
		</div>
	</header>

	<nav class="hauptnavigation" aria-label="Hauptnavigation">
		{#each hauptnavigation as eintrag (eintrag.pfad)}
			{@const aktiv = istAktiv(eintrag.pfad, page.url.pathname)}
			<a href={resolve(eintrag.pfad)} class:aktiv aria-current={aktiv ? 'page' : undefined}>
				{eintrag.titel}
			</a>
		{/each}
	</nav>

	<main>
		{@render children()}
	</main>
</div>

<style>
	.app {
		display: grid;
		grid-template-rows: auto auto 1fr;
		min-height: 100vh;
	}

	.app-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		height: 48px;
		padding: 0 var(--abstand-6);
		background: var(--farbe-dunkel);
		color: #ffffff;
	}

	.marke {
		display: flex;
		align-items: center;
		gap: var(--abstand-3);
		font: 600 16px/1 var(--schrift);
		text-decoration: none;
	}

	.markenzeichen {
		width: 12px;
		height: 20px;
		border-radius: 2px;
		background: var(--farbe-akzent);
	}

	.app-bar-rechts {
		display: flex;
		align-items: center;
		gap: var(--abstand-4);
	}

	.nebenlink {
		color: var(--farbe-rahmen);
		font: var(--text-hilfe);
	}

	.hauptnavigation {
		display: flex;
		gap: var(--abstand-1);
		padding: 0 var(--abstand-5);
		overflow-x: auto;
		border-bottom: 1px solid var(--farbe-rahmen);
		background: var(--farbe-flaeche);
	}

	.hauptnavigation a {
		padding: var(--abstand-3) var(--abstand-3) 9px;
		border-bottom: 3px solid transparent;
		color: var(--farbe-dunkelgrau);
		font: 400 14px/1.2 var(--schrift);
		text-decoration: none;
		white-space: nowrap;
	}

	.hauptnavigation a:hover {
		color: var(--farbe-dunkel);
		background: var(--farbe-flaeche-sekundaer);
	}

	/* Aktive Ansicht über Akzentlinie und Schriftgewicht, nicht nur über Farbe. */
	.hauptnavigation a.aktiv {
		border-bottom-color: var(--farbe-akzent);
		color: var(--farbe-dunkel);
		font-weight: 700;
	}

	main {
		display: grid;
		align-content: start;
		gap: var(--abstand-4);
		padding: var(--abstand-5) var(--abstand-6) var(--abstand-10);
	}
</style>
