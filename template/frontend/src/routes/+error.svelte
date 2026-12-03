<script lang="ts">
	import { page } from '$app/state';
	import { Button } from '#lib/components/ui/button/index.js';
	import * as Card from '#lib/components/ui/card/index.js';
	import { m } from '#lib/messages.js';
</script>

<svelte:head>
	<title>{page.status}</title>
</svelte:head>

<div class="mx-auto flex max-w-md justify-center py-16">
	<Card.Root class="w-full text-center">
		<Card.Header>
			<h1 class="text-5xl font-bold tracking-tight">{page.status}</h1>
			<Card.Description class="text-base">{page.error?.message}</Card.Description>
		</Card.Header>
		<Card.Content>
			<Button href="/">{m.error_back_home()}</Button>
		</Card.Content>
	</Card.Root>
</div>
