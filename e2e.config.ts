import type { E2EConfig } from 'e2e';
import { web } from '@e2e-dev/web';
import { htmlReporter } from '@e2e-dev/html-reporter';
import { chatgpt } from 'e2e/oauth/chatgpt';

export default {
  agents: {
    default: {
      model: chatgpt('gpt-6.1-sol'),
    },
  },

  reporters: ['list', htmlReporter()],

  targets: [{
    engine: web(),
    app: {
      url: process.env.APP_URL ?? 'http://localhost:8501',
    },
  }],
} satisfies E2EConfig;
