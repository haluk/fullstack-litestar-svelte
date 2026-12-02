export type Theme = 'light' | 'dark' | 'system';

export const THEME_KEY = 'theme';

const THEMES: readonly Theme[] = ['light', 'dark', 'system'];

export function getTheme(): Theme {
	try {
		const stored = localStorage.getItem(THEME_KEY);
		return THEMES.find((theme) => theme === stored) ?? 'system';
	} catch {
		return 'system';
	}
}

// The inline script in app.html applies the same rule before first paint.
export function setTheme(theme: Theme): void {
	try {
		localStorage.setItem(THEME_KEY, theme);
	} catch {
		// storage blocked: the theme still applies for this page view
	}
	const dark =
		theme === 'dark' || (theme === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
	document.documentElement.classList.toggle('dark', dark);
}
