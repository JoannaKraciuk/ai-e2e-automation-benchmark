import { test as base } from '@e2e-dev/web';
import { expect } from 'e2e';
import { JobOfferPage } from '../pages/JobOfferPage.ts';
import { defaults, hybridMode, notes, position, salary } from '../test-data/job-offer.ts';

const test = base.extend<{ offer: JobOfferPage }>({
  offer: async ({ app, screen }, use) => {
    await app.open('/');
    await use(new JobOfferPage(screen));
  },
});

test.describe('Formularz oferty pracy', () => {
  test('pokazuje początkowe ustawienia oferty', async ({ offer }) => {
    await expect(offer.offerLink).toHaveValue('');
    for (const [key, value] of defaults) {
      await expect(offer.dropdown(key)).toHaveValue(value);
    }
    await expect(offer.saveButton).toBeVisible();
  });

  test('pozwala wybrać hybrydowy tryb pracy', async ({ offer }) => {
    await offer.selectWorkMode(hybridMode);

    await expect(offer.dropdown('workMode')).toHaveValue(hybridMode);
  });

  const cases = [
    { name: 'dane stanowiska', fields: position },
    { name: 'wynagrodzenie', fields: salary },
    { name: 'notatki rekrutacyjne', fields: notes },
  ];

  for (const { name, fields } of cases) {
    test(`zachowuje wpisane wartości w formularzu – ${name}`, async ({ offer }) => {
      await offer.fillFields(fields);

      for (const [key, value] of fields) {
        await expect(offer.textField(key)).toHaveValue(value);
      }
    });
  }
});
