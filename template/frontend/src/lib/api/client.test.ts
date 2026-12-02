import { describe, expect, it, vi } from 'vitest';
import { apiClient } from './client.js';

describe('apiClient', () => {
	it('sends requests to the event origin through the event fetch', async () => {
		const spy = vi.fn(async () => Response.json({ status: 'ok' }));
		const client = apiClient({ url: new URL('https://app.example.com/x'), fetch: spy });

		await client.GET('/api/health');

		expect(spy).toHaveBeenCalledOnce();
		const [request] = spy.mock.calls[0] as unknown as [Request];
		expect(request.url).toBe('https://app.example.com/api/health');
		expect(request.method).toBe('GET');
	});
});
