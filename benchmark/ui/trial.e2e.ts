import { writeFileSync } from 'node:fs';
import { test, type WebFixtures } from '@e2e-dev/web';
import { expect } from 'e2e';
import { JobOfferPage } from './.work/JobOfferPage.ts';
import { hybridMode, position } from '../../test-data/job-offer.ts';

const params = { ...Object.fromEntries(position), mode: hybridMode };
const fields = 'Firma = {company}, Stanowisko = {title}, Lokalizacja = {location}, Forma umowy = {contract}, Technologie = {technologies}, Tryb = {mode}';

async function snapshot(browser: WebFixtures['browser'], phase: string) {
  const values = await browser.evaluate(() => {
    const form = document.querySelector('[data-testid="stForm"]')!;
    const texts = Array.from(form.querySelectorAll<HTMLInputElement>('[data-testid="stTextInputField"]'));
    return {
      inputs: texts.map(input => ({
        name: input.getAttribute('aria-label'),
        value: input.value,
        key: input.closest('[class*="st-key-"]')?.className.split(' ').find(c => c.startsWith('st-key-')),
      })),
      mode: form.querySelector('.st-key-work_mode')?.outerHTML ?? null,
      save: form.querySelector('button[kind="secondaryFormSubmit"], [data-testid="stBaseButton-secondaryFormSubmit"]')?.textContent,
    };
  });
  writeFileSync(process.env.UI_LOG + '/' + phase + '.json', JSON.stringify(values));
}

test('Formularz – dane stanowiska i dostępność zapisu', async ({ app, screen, browser, agent }) => {
  await browser.setViewport({ width: 1280, height: 2600 });
  await app.open('/');
  await screen.getByRole('textbox', 'Następny krok').waitFor();
  await screen.getByRole('combobox', 'Tryb').waitFor();
  await screen.getByTestId('stBaseButton-secondaryFormSubmit').waitFor();
  await snapshot(browser, 'before');
  try {
    if (process.env.UI_VARIANT === 'A') {
      const offer = new JobOfferPage(screen);
      await offer.fillFields(position);
      await offer.selectWorkMode(hybridMode);
      for (const [key, value] of position) {
        await expect(offer.textField(key)).toHaveValue(value);
      }
      await expect(offer.dropdown('workMode')).toHaveValue(hybridMode);
      await expect(offer.saveButton).toBeVisible();
    } else {
      await agent.act(
        'Replace the five text values, then select the Tryb option. ' + fields +
        '. Do not submit, save, press Enter in text fields, or use any other controls.',
        { params }
      );
      await agent.assert(
        'Each of the six form values matches exactly. ' + fields +
        '. A button for saving the offer (Zapisz ofertę) is visible. Equivalent Polish labels are acceptable.',
        { params }
      );
    }
  } finally {
    await snapshot(browser, 'after');
  }
});
