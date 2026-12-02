import { fail, redirect } from '@sveltejs/kit';
import { apiClient } from '#lib/api/client.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	// Authorization injected by handleFetch
	const { data, response } = await apiClient(event).GET('/api/items');
	if (response.status === 401) throw redirect(303, '/login?returnTo=/items');
	return { items: data ?? [] };
};

export const actions: Actions = {
	create: async (event) => {
		const form = await event.request.formData();
		const { response } = await apiClient(event).POST('/api/items', {
			body: {
				name: String(form.get('name') ?? ''),
				description: (form.get('description') as string) || null
			}
		});
		if (!response.ok) return fail(400, { error: 'Could not create item' });
		return { success: true };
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
