import { fireEvent, render, screen } from '@testing-library/svelte';
import { describe, expect, it, vi } from 'vitest';
import { locales } from '#lib/paraglide/runtime.js';
import LocaleSwitcher from './LocaleSwitcher.svelte';

describe('LocaleSwitcher', () => {
	it('offers every locale and marks the current one', () => {
		render(LocaleSwitcher);
		const buttons = screen.getAllByRole('button');
		expect(buttons).toHaveLength(locales.length);
		expect(buttons.filter((b) => b.getAttribute('aria-pressed') === 'true')).toHaveLength(1);
	});

	it('stores the choice in the locale cookie', async () => {
		// setLocale reloads the page in browsers; jsdom cannot, so stub it
		vi.stubGlobal('location', { ...window.location, reload: vi.fn() });
		render(LocaleSwitcher);
		await fireEvent.click(screen.getAllByRole('button')[locales.length - 1]);
		expect(document.cookie).toContain(`PARAGLIDE_LOCALE=${locales[locales.length - 1]}`);
		vi.unstubAllGlobals();
	});
});
