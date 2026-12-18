import { test } from './setup.ts';
import { hybridMode, position } from '../../test-data/job-offer.ts';

const params = { ...Object.fromEntries(position), mode: hybridMode };
const fields = 'Firma = {company}, Stanowisko = {title}, Lokalizacja = {location}, Forma umowy = {contract}, Technologie = {technologies}, Tryb = {mode}';

test('AI – dane stanowiska i tryb pracy', async ({ offer, agent }) => {
  await agent.act(
    'Replace the five text values, then select the Tryb option. ' + fields +
    '. Do not submit, save, press Enter in text fields, or use any other controls.',
    { params }
  );
  await agent.assert('Each of the six form values matches exactly. ' + fields, { params });
});
