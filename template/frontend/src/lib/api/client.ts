import type { RequestEvent } from '@sveltejs/kit';
import createClient from 'openapi-fetch';
import type { paths } from './schema.js';

/**
 * Typed API client for server-side loads and actions.
 *
 * openapi-fetch builds a `Request`, so `baseUrl` must be absolute; the request still goes
 * through `event.fetch`, which runs `handleFetch` (auth header, INTERNAL_API_URL, request id).
 */
export function apiClient(event: Pick<RequestEvent, 'fetch' | 'url'>) {
	return createClient<paths>({ baseUrl: event.url.origin, fetch: event.fetch });
}
