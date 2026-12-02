import { error, redirect } from '@sveltejs/kit';
import { apiClient } from '#lib/api/client.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	if (!event.locals.token) throw redirect(303, '/login?returnTo=/dashboard');
	// Authorization injected by handleFetch
	const { data, response } = await apiClient(event).GET('/api/dashboard');
	if (response.status === 401) throw redirect(303, '/login?returnTo=/dashboard');
	if (!data) throw error(502, 'Could not load the dashboard');
	return { summary: data };
};
