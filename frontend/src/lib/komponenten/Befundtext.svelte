<script lang="ts">
	/** Beobachtung (Fakten) und Interpretation (Möglichkeit) strikt getrennt. */
	interface Props {
		beobachtung: string;
		interpretation: string | null;
		einflussfaktoren: string | null;
		begruendung: string;
	}

	let { beobachtung, interpretation, einflussfaktoren, begruendung }: Props = $props();
</script>

<dl class="befund">
	<div class="block beobachtung">
		<dt>Beobachtung <span class="hilfetext">(gemessene Fakten)</span></dt>
		<dd>{beobachtung}</dd>
	</div>
	<div class="block interpretation">
		<dt>Interpretation <span class="hilfetext">(Möglichkeit, keine Ursache)</span></dt>
		<dd>{interpretation ?? '–'}</dd>
	</div>
	<div class="block">
		<dt>Mögliche Einflussfaktoren</dt>
		<dd>{einflussfaktoren ?? '–'}</dd>
	</div>
	<div class="block">
		<dt>Begründung (Regel und Methodik)</dt>
		<dd>{begruendung}</dd>
	</div>
</dl>

<style>
	.befund {
		display: grid;
		gap: var(--abstand-3);
		margin: 0;
	}

	.block {
		padding: var(--abstand-2) var(--abstand-3);
		border-left: 3px solid var(--farbe-rahmen);
	}

	.beobachtung {
		border-left-color: var(--farbe-dunkelgrau);
	}

	.interpretation {
		border-left-style: dashed;
	}

	dt {
		margin-bottom: var(--abstand-1);
		font-weight: 600;
	}

	dd {
		margin: 0;
		white-space: pre-line;
		font-variant-numeric: tabular-nums;
	}
</style>
