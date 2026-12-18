
import { test } from '@e2e-dev/web';
import { expect } from 'e2e';

test('AI fills job offer form', async ({ app, agent, screen }) => {
  await app.open('/');

  await expect(
    screen.getByRole('heading', 'Job Offer Analyzer')
  ).toBeVisible();

  await agent.act(
    'Fill the Firma field with Test Company and the Stanowisko field with QA Engineer. Do not submit or save the form.'
  );

  await agent.assert(
    'The Firma field contains Test Company and the Stanowisko field contains QA Engineer.'
  );
});