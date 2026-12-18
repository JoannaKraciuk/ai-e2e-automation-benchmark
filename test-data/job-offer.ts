import type { SelectField, TextField } from '../pages/JobOfferPage.ts';

export const hybridMode = 'Hybrid';

export const defaults = [
  ['availability', 'Dostępna'],
  ['status', 'Nowa'],
  ['priority', 'Do uzupełnienia'],
  ['workMode', 'Do uzupełnienia'],
  ['seniority', 'Do uzupełnienia'],
  ['currency', 'Do uzupełnienia'],
  ['payPeriod', 'Do uzupełnienia'],
  ['taxBasis', 'Do uzupełnienia'],
] as const satisfies readonly SelectField[];

export const position = [
  ['company', 'Test Labs'],
  ['title', 'QA Engineer'],
  ['location', 'Łódź'],
  ['contract', 'B2B'],
  ['technologies', 'TypeScript, SQL'],
] as const satisfies readonly TextField[];

export const salary = [
  ['expectations', '18000'],
  ['sourceRate', '4000–5000 EUR miesięcznie'],
  ['minimum', '4000'],
  ['maximum', '5000'],
  ['exchangeRate', '4.20'],
  ['exchangeDate', '2026-01-15'],
  ['monthlyMin', '16800'],
  ['monthlyMax', '21000'],
  ['hourlyMin', '105'],
  ['hourlyMax', '131.25'],
  ['assumptions', '160 godzin miesięcznie'],
] as const satisfies readonly TextField[];

export const notes = [
  ['mustHave', 'Testy API\nSQL'],
  ['niceToHave', 'Docker'],
  ['risks', 'Dyżury weekendowe'],
  ['nextStep', 'Ustalić termin rozmowy'],
] as const satisfies readonly TextField[];
