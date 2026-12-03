import { z } from 'zod';

/** Mirrors the backend's `ItemCreate` limits (name 1-200, description up to 2000). */
export const itemCreateSchema = z.object({
	name: z.string().trim().min(1).max(200),
	description: z.string().trim().max(2000).optional()
});

export type ItemCreate = z.infer<typeof itemCreateSchema>;
