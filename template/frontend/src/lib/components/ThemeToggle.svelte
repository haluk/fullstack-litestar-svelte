<script lang="ts">
	import { Monitor, Moon, Sun } from '@lucide/svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { m } from '#lib/messages.js';
	import { getTheme, setTheme, type Theme } from '#lib/theme.js';

	const order: Theme[] = ['light', 'dark', 'system'];
	const names: Record<Theme, () => string> = {
		light: m.theme_light,
		dark: m.theme_dark,
		system: m.theme_system
	};
	let theme = $state<Theme>(getTheme());

	function cycle() {
		theme = order[(order.indexOf(theme) + 1) % order.length];
		setTheme(theme);
	}
</script>

<Button
	variant="ghost"
	size="icon"
	aria-label={m.theme_label({ theme: names[theme]() })}
	onclick={cycle}
>
	{#if theme === 'light'}
		<Sun aria-hidden="true" />
	{:else if theme === 'dark'}
		<Moon aria-hidden="true" />
	{:else}
		<Monitor aria-hidden="true" />
	{/if}
</Button>
