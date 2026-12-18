import { expect } from 'e2e';
import { test } from './setup.ts';
import { hybridMode, position } from '../../test-data/job-offer.ts';

test('POM – dane stanowiska i tryb pracy', async ({ offer }) => {
  await offer.fillFields(position);
  await offer.selectWorkMode(hybridMode);

  for (const [key, value] of position) {
    await expect(offer.textField(key)).toHaveValue(value);
  }
  await expect(offer.dropdown('workMode')).toHaveValue(hybridMode);
});
