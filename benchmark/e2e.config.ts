import base from '../e2e.config.ts';
import type { E2EConfig } from 'e2e';
import { web } from '@e2e-dev/web';

export default {
  agents: base.agents,
  tests: 'scenarios/*.e2e.ts',
  targets: [{ engine: web(), app: { url: 'http://127.0.0.1:18501' } }],
} satisfies E2EConfig;
