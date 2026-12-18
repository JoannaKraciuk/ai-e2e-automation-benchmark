import { test as base } from '@e2e-dev/web';
import { expect } from 'e2e';
import { JobOfferPage } from '../../pages/JobOfferPage.ts';
import { position } from '../../test-data/job-offer.ts';

export const test = base.extend<{ offer: JobOfferPage }>({
  offer: async ({ app, screen }, use) => {
    await app.open('/');
    const page = new JobOfferPage(screen);
    for (const [key] of position) {
      await expect(page.textField(key)).toHaveValue(
        key === 'company' || key === 'title' ? '' : 'Do uzupełnienia'
      );
    }
    await expect(page.dropdown('workMode')).toHaveValue('Do uzupełnienia');
    await use(page);
  },
});
