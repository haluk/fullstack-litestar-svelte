import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const start = vi.fn();
const NodeSDK = vi.fn(function () {
	return { start };
});

vi.mock('@opentelemetry/sdk-node', () => ({ NodeSDK }));
vi.mock('@opentelemetry/exporter-trace-otlp-proto', () => ({ OTLPTraceExporter: vi.fn() }));
vi.mock('@opentelemetry/auto-instrumentations-node', () => ({
	getNodeAutoInstrumentations: vi.fn(() => [])
}));

describe('instrumentation.server', () => {
	beforeEach(() => {
		vi.resetModules();
		start.mockClear();
		NodeSDK.mockClear();
	});
	afterEach(() => {
		vi.unstubAllEnvs();
	});

	it('does not construct the SDK when no endpoint is configured', async () => {
		vi.stubEnv('OTEL_EXPORTER_OTLP_ENDPOINT', '');
		await import('./instrumentation.server');
		expect(NodeSDK).not.toHaveBeenCalled();
	});

	it('starts the SDK once when an endpoint is configured', async () => {
		vi.stubEnv('OTEL_EXPORTER_OTLP_ENDPOINT', 'http://jaeger:4318');
		await import('./instrumentation.server');
		expect(NodeSDK).toHaveBeenCalledOnce();
		expect(start).toHaveBeenCalledOnce();
	});
});
