<script lang="ts">
	import { superForm } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import { Button } from '#lib/components/ui/button/index.js';
	import { Input } from '#lib/components/ui/input/index.js';
	import { Label } from '#lib/components/ui/label/index.js';
	import ItemList from '#lib/components/ItemList.svelte';
	import { m } from '#lib/messages.js';
	import { itemCreateSchema } from '#lib/schemas/item.js';

	let { data, form: actionData } = $props();

	// superForm takes the initial form snapshot once and manages its own state afterwards
	// svelte-ignore state_referenced_locally
	const { form, errors, enhance } = superForm(data.form, {
		validators: zod4Client(itemCreateSchema)
	});
</script>

<h1 class="mb-4 text-xl font-semibold">{m.items_title()}</h1>

<form method="POST" action="?/create" use:enhance class="mb-6 flex items-start gap-2">
	<div class="flex flex-col gap-1">
		<Label for="name">{m.items_name()}</Label>
		<Input
			id="name"
			name="name"
			bind:value={$form.name}
			aria-required="true"
			aria-invalid={$errors.name ? 'true' : undefined}
			aria-describedby={$errors.name ? 'name-error' : undefined}
		/>
		{#if $errors.name}<p id="name-error" class="text-sm text-destructive">{$errors.name[0]}</p>{/if}
	</div>
	<div class="flex flex-col gap-1">
		<Label for="description">{m.items_description()}</Label>
		<Input
			id="description"
			name="description"
			bind:value={$form.description}
			aria-invalid={$errors.description ? 'true' : undefined}
			aria-describedby={$errors.description ? 'description-error' : undefined}
		/>
		{#if $errors.description}
			<p id="description-error" class="text-sm text-destructive">{$errors.description[0]}</p>
		{/if}
	</div>
	<Button type="submit" class="mt-6">{m.items_add()}</Button>
</form>
{#if $errors._errors}<p class="text-sm text-destructive" role="alert">{$errors._errors[0]}</p>{/if}
{#if actionData && 'error' in actionData}
	<p class="text-sm text-destructive" role="alert">{actionData.error}</p>
{/if}

<ItemList items={data.items} />
