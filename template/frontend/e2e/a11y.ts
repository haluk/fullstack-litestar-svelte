import AxeBuilder from '@axe-core/playwright';
import { expect, type Page } from '@playwright/test';

const FAILING_IMPACTS = ['serious', 'critical'];

/** Fail when axe finds serious or critical violations, listing rule ids and targets. */
export async function expectNoA11yViolations(page: Page): Promise<void> {
	const { violations } = await new AxeBuilder({ page }).analyze();
	const failing = violations
		.filter((violation) => violation.impact && FAILING_IMPACTS.includes(violation.impact))
		.map((violation) => ({
			rule: violation.id,
			impact: violation.impact,
			targets: violation.nodes.map((node) => node.target.join(' '))
		}));
	expect(failing, `accessibility violations:\n${JSON.stringify(failing, null, 2)}`).toEqual([]);
}
