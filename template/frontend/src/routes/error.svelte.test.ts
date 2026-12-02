import { render, screen } from '@testing-library/svelte';
import { describe, expect, it, vi } from 'vitest';

vi.mock('$app/state', () => ({
	page: { status: 404, error: { message: 'Not Found' } }
}));

import ErrorPage from './+error.svelte';

describe('+error.svelte', () => {
	it('shows the status, the message and a way back home', () => {
		render(ErrorPage);
		expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('404');
		expect(screen.getByText('Not Found')).toBeInTheDocument();
		expect(screen.getByRole('link', { name: /home/i })).toHaveAttribute('href', '/');
	});
});
