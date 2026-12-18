import base from '../e2e.config.ts';

export default { ...base, projectId: process.env.REPLAY_PROJECT, tests: '*.e2e.ts' };
