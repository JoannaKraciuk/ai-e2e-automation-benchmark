import type { TestFixtures } from 'e2e';

const selectLabels = {
  availability: 'Dostępność',
  status: 'Status',
  priority: 'Priorytet',
  workMode: 'Tryb',
  seniority: 'Poziom',
  currency: 'Waluta',
  payPeriod: 'Okres stawki',
  taxBasis: 'Brutto/netto',
} as const;

const textLabels = {
  company: 'Firma',
  title: 'Stanowisko',
  location: 'Lokalizacja',
  contract: 'Forma umowy',
  technologies: 'Technologie',
  expectations: 'Stawka / oczekiwania (PLN)',
  sourceRate: 'Stawka źródłowa',
  minimum: 'Stawka min',
  maximum: 'Stawka max',
  exchangeRate: 'Kurs waluty',
  exchangeDate: 'Data kursu',
  monthlyMin: 'PLN min miesięcznie',
  monthlyMax: 'PLN max miesięcznie',
  hourlyMin: 'PLN min godzinowo',
  hourlyMax: 'PLN max godzinowo',
  assumptions: 'Założenia przeliczenia',
  mustHave: 'Must-have skrót',
  niceToHave: 'Nice-to-have skrót',
  risks: 'Ryzyka / uwagi',
  nextStep: 'Następny krok',
} as const;

type TextKey = keyof typeof textLabels;
type SelectKey = keyof typeof selectLabels;
export type TextField = readonly [key: TextKey, value: string];
export type SelectField = readonly [key: SelectKey, value: string];

export class JobOfferPage {
  constructor(private readonly screen: TestFixtures['screen']) {}

  get offerLink() {
    return this.screen.getByRole('textbox', 'Link do oferty');
  }

  get saveButton() {
    return this.screen.getByRole('button', 'Zapisz ofertę');
  }

  textField(key: TextKey) {
    return this.screen.getByRole('textbox', textLabels[key]);
  }

  dropdown(key: SelectKey) {
    return this.screen.getByRole('combobox', selectLabels[key]);
  }

  async selectWorkMode(mode: string): Promise<void> {
    await this.dropdown('workMode').click();
    await this.screen.getByRole('option', mode).click();
  }

  async fillFields(fields: readonly TextField[]): Promise<void> {
    for (const [key, value] of fields) {
      await this.textField(key).fill(value);
    }
  }
}
