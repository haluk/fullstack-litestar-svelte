import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { THEME_KEY, getTheme, setTheme } from './theme.js';

function mockPrefersDark(matches: boolean) {
	vi.stubGlobal(
		'matchMedia',
		vi.fn().mockReturnValue({ matches, addEventListener: vi.fn(), removeEventListener: vi.fn() })
	);
}

describe('theme', () => {
	beforeEach(() => {
		localStorage.clear();
		document.documentElement.classList.remove('dark');
		mockPrefersDark(false);
	});

	afterEach(() => {
		vi.unstubAllGlobals();
	});

	it('defaults to system', () => {
		expect(getTheme()).toBe('system');
	});

	it('ignores an unknown stored value', () => {
		localStorage.setItem(THEME_KEY, 'purple');
		expect(getTheme()).toBe('system');
	});

	it('persists dark and adds the dark class', () => {
		setTheme('dark');
		expect(document.documentElement.classList.contains('dark')).toBe(true);
		expect(localStorage.getItem(THEME_KEY)).toBe('dark');
		expect(getTheme()).toBe('dark');
	});

	it('light removes the dark class', () => {
		document.documentElement.classList.add('dark');
		setTheme('light');
		expect(document.documentElement.classList.contains('dark')).toBe(false);
		expect(getTheme()).toBe('light');
	});

	it('system follows the OS preference', () => {
		mockPrefersDark(true);
		setTheme('system');
		expect(document.documentElement.classList.contains('dark')).toBe(true);
		mockPrefersDark(false);
		setTheme('system');
		expect(document.documentElement.classList.contains('dark')).toBe(false);
	});

	it('still applies the theme when storage is unavailable', () => {
		vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
			throw new Error('blocked');
		});
		expect(() => setTheme('dark')).not.toThrow();
		expect(document.documentElement.classList.contains('dark')).toBe(true);
		vi.restoreAllMocks();
	});
});
