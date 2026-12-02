import { fireEvent, render, screen } from '@testing-library/svelte';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import ThemeToggle from './ThemeToggle.svelte';

describe('ThemeToggle', () => {
	beforeEach(() => {
		localStorage.clear();
		document.documentElement.classList.remove('dark');
		vi.stubGlobal(
			'matchMedia',
			vi.fn().mockReturnValue({ matches: false, addEventListener: vi.fn() })
		);
	});

	afterEach(() => {
		vi.unstubAllGlobals();
	});

	it('cycles light, dark, system with an accessible label', async () => {
		render(ThemeToggle);
		const button = screen.getByRole('button');
		expect(button).toHaveAccessibleName('Theme: system');

		await fireEvent.click(button);
		expect(button).toHaveAccessibleName('Theme: light');
		expect(document.documentElement.classList.contains('dark')).toBe(false);

		await fireEvent.click(button);
		expect(button).toHaveAccessibleName('Theme: dark');
		expect(document.documentElement.classList.contains('dark')).toBe(true);

		await fireEvent.click(button);
		expect(button).toHaveAccessibleName('Theme: system');
	});

	it('starts from the stored theme', () => {
		localStorage.setItem('theme', 'dark');
		render(ThemeToggle);
		expect(screen.getByRole('button')).toHaveAccessibleName('Theme: dark');
	});
});
