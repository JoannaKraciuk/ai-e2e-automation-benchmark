import { writeFileSync } from 'node:fs';
import { test, type WebFixtures } from '@e2e-dev/web';
import { expect } from 'e2e';
import { JobOfferPage } from '../../pages/JobOfferPage.ts';
import { hybridMode, position } from '../../test-data/job-offer.ts';

const params = { ...Object.fromEntries(position), mode: hybridMode };
const fields = 'Firma = {company}, Stanowisko = {title}, Lokalizacja = {location}, Forma umowy = {contract}, Technologie = {technologies}, Tryb = {mode}';
const warning = 'Uzupełnij pole: Link do oferty';

async function snapshot(browser: WebFixtures['browser'], phase: string) {
  const values = await browser.evaluate(() => {
    const keys = ['company', 'title', 'location', 'contract_type', 'technologies', 'work_mode', 'link'];
    return {
      fields: Object.fromEntries(keys.map(key =>
        [key, document.querySelector<HTMLInputElement>('.st-key-' + key + ' input')?.value ?? null])),
      errors: Array.from(document.querySelectorAll('[data-testid="stAlert"]'), el => el.textContent?.trim()),
    };
  });
  writeFileSync(process.env.LOG_DIR + '/' + phase + '.json', JSON.stringify(values));
}

// Keep the test identity and act instruction of the stage 2 recording.
test('Formularz – dane stanowiska i dostępność zapisu', async ({ app, screen, browser, agent }) => {
  const offer = new JobOfferPage(screen);
  const pom = process.env.VARIANT === 'A';
  await browser.setViewport({ width: 1280, height: 2600 });
  await app.open('/');
  await offer.dropdown('workMode').waitFor();
  await offer.saveButton.waitFor();
  if (pom) {
    await offer.fillFields(position);
    await offer.selectWorkMode(hybridMode);
  } else {
    await agent.act(
      'Replace the five text values, then select the Tryb option. ' + fields +
      '. Do not submit, save, press Enter in text fields, or use any other controls.',
      { params }
    );
  }
  await snapshot(browser, 'before');
  // Only the isolated validation build has this marker. Its write path is removed.
  await screen.getByText('Tryb testowy bez zapisu').waitFor();
  await offer.saveButton.click();
  await screen.getByText('Walidacja zakończona').waitFor();
  await snapshot(browser, 'after');
  try {
    if (pom) {
      await expect(screen.getByText(warning)).toBeVisible();
      for (const [key, value] of position) {
        await expect(offer.textField(key)).toHaveValue(value);
      }
      await expect(offer.dropdown('workMode')).toHaveValue(hybridMode);
    } else {
      await agent.assert(
        'The validation message "Uzupełnij pole: Link do oferty" is visible AND all six current form values match exactly: ' +
        fields + '. Fail if the message is missing or any value differs.', { params }
      );
    }
  } finally {
    await snapshot(browser, 'end');
  }
});
