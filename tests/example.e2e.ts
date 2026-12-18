import { test } from '@e2e-dev/web';
import { expect } from 'e2e';

test('Job Offer Analyzer opens correctly', async ({ app, screen }) => {
  await app.open('/');

  await expect(
    screen.getByRole('heading', 'Job Offer Analyzer')
  ).toBeVisible();

  await expect(
    screen.getByRole('textbox', 'Link do oferty')
  ).toBeVisible();

  await expect(
    screen.getByRole('button', 'Pobierz dane')
  ).toBeVisible();
});
