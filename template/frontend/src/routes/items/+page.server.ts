import { fail, redirect } from '@sveltejs/kit';
import { setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { apiClient } from '#lib/api/client.js';
import { itemCreateSchema } from '#lib/schemas/item.js';
import type { Actions, PageServerLoad } from './$types';

const FIELDS = ['name', 'description'] as const;

/** Litestar validation errors list the offending fields in `extra`; never forward the raw body. */
function fieldErrors(error: unknown): Partial<Record<(typeof FIELDS)[number], string>> {
	const extra = (error as { extra?: unknown } | undefined)?.extra;
	const out: Partial<Record<(typeof FIELDS)[number], string>> = {};
	if (!Array.isArray(extra)) return out;
	for (const entry of extra) {
		const key = (entry as { key?: unknown } | null)?.key;
		const field = FIELDS.find((f) => f === key);
		if (field) out[field] = 'Invalid value';
	}
	return out;
}

export const load: PageServerLoad = async (event) => {
	// Authorization injected by handleFetch
	const { data, response } = await apiClient(event).GET('/api/items');
	if (response.status === 401) throw redirect(303, '/login?returnTo=/items');
	const form = await superValidate(zod4(itemCreateSchema));
	return { items: data ?? [], form };
};

export const actions: Actions = {
	create: async (event) => {
		const form = await superValidate(event.request, zod4(itemCreateSchema));
		if (!form.valid) return fail(400, { form });

		const { response, error } = await apiClient(event).POST('/api/items', {
			body: { name: form.data.name, description: form.data.description ?? null }
		});
		if (!response.ok) {
			if (response.status === 401) throw redirect(303, '/login?returnTo=/items');
			const fields = fieldErrors(error);
			const names = Object.keys(fields) as (keyof typeof fields)[];
			if (response.status === 400 && names.length > 0) {
				for (const name of names) setError(form, name, fields[name] as string);
				return fail(400, { form });
			}
			return setError(form, 'Could not create item', { status: 400 });
		}
		return { form };
	},
	delete: async (event) => {
		const form = await event.request.formData();
		const { response } = await apiClient(event).DELETE('/api/items/{item_id}', {
			params: { path: { item_id: String(form.get('id')) } }
		});
		if (!response.ok) return fail(400, { error: 'Could not delete item' });
		return { success: true };
	}
};
