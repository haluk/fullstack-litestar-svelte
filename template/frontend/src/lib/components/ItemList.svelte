<script lang="ts">
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '#lib/components/ui/table/index.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import { m } from '#lib/messages.js';

	export interface Item {
		id: string;
		name: string;
		description: string | null;
		created_at: string;
	}

	let { items }: { items: Item[] } = $props();
</script>

{#if items.length === 0}
	<p class="text-muted-foreground">{m.items_empty()}</p>
{:else}
	<Table>
		<TableHeader>
			<TableRow>
				<TableHead>{m.items_name()}</TableHead>
				<TableHead>{m.items_description()}</TableHead>
				<TableHead>{m.items_actions()}</TableHead>
			</TableRow>
		</TableHeader>
		<TableBody>
			{#each items as item (item.id)}
				<TableRow>
					<TableCell>{item.name}</TableCell>
					<TableCell>{item.description ?? '—'}</TableCell>
					<TableCell>
						<form method="POST" action="?/delete">
							<input type="hidden" name="id" value={item.id} />
							<Button type="submit" variant="destructive" size="sm">{m.items_delete()}</Button>
						</form>
					</TableCell>
				</TableRow>
			{/each}
		</TableBody>
	</Table>
{/if}
