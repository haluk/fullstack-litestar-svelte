<script lang="ts">
	import { Monitor, Moon, Sun } from '@lucide/svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { getTheme, setTheme, type Theme } from '#lib/theme.js';

	const order: Theme[] = ['light', 'dark', 'system'];
	let theme = $state<Theme>(getTheme());

	function cycle() {
		theme = order[(order.indexOf(theme) + 1) % order.length];
		setTheme(theme);
	}
</script>

<Button variant="ghost" size="icon" aria-label="Theme: {theme}" onclick={cycle}>
	{#if theme === 'light'}
		<Sun aria-hidden="true" />
	{:else if theme === 'dark'}
		<Moon aria-hidden="true" />
	{:else}
		<Monitor aria-hidden="true" />
	{/if}
</Button>
