<script lang="ts">
	import { Button } from '#lib/components/ui/button/index.js';
	import { m } from '#lib/messages.js';
	import { getLocale, locales, setLocale } from '#lib/paraglide/runtime.js';

	// each language is named in itself, e.g. "Deutsch"
	const name = (locale: string) => new Intl.DisplayNames([locale], { type: 'language' }).of(locale);
</script>

<div class="flex items-center gap-1" role="group" aria-label={m.locale_switcher_label()}>
	{#each locales as locale (locale)}
		<Button
			variant={locale === getLocale() ? 'secondary' : 'ghost'}
			size="sm"
			lang={locale}
			aria-pressed={locale === getLocale()}
			onclick={() => setLocale(locale)}
		>
			{name(locale) ?? locale}
		</Button>
	{/each}
</div>
