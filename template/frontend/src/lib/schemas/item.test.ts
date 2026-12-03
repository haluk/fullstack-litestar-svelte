import { describe, expect, it } from 'vitest';
import { itemCreateSchema } from './item.js';

describe('itemCreateSchema', () => {
	it('accepts a name without a description', () => {
		const r = itemCreateSchema.safeParse({ name: 'Widget' });
		expect(r.success).toBe(true);
	});

	it('trims whitespace', () => {
		const r = itemCreateSchema.parse({ name: '  Widget  ', description: ' a thing ' });
		expect(r).toEqual({ name: 'Widget', description: 'a thing' });
	});

	it('rejects an empty name', () => {
		expect(itemCreateSchema.safeParse({ name: '' }).success).toBe(false);
	});

	it('rejects a whitespace-only name', () => {
		expect(itemCreateSchema.safeParse({ name: '   ' }).success).toBe(false);
	});

	it('rejects a 201-character name and accepts 200', () => {
		expect(itemCreateSchema.safeParse({ name: 'x'.repeat(201) }).success).toBe(false);
		expect(itemCreateSchema.safeParse({ name: 'x'.repeat(200) }).success).toBe(true);
	});

	it('rejects a description over 2000 characters', () => {
		expect(itemCreateSchema.safeParse({ name: 'a', description: 'x'.repeat(2001) }).success).toBe(
			false
		);
	});
});
