# Job Offer Tracker

The [Streamlit UI](../ui.py) lets a user fetch a job posting, review parsed fields and keep a local Excel tracker. The UI and workbook use Polish labels. The code uses English field keys.

| Area | Implementation | Demo |
|---|---|---|
| Review | [Fetch and parse offers](../src/job_offer_analyzer/fetch_offer.py) and [normalize salaries](../src/job_offer_analyzer/salary_parser.py) | [Form](screenshots/main-application.png) |
| Track | [Write offers and refresh workbook tables](../src/job_offer_analyzer/excel_writer.py) | [Offers](screenshots/offers-worksheet.png) and [dashboard](screenshots/dashboard.png) |
| Follow up | [Check availability](../src/job_offer_analyzer/offer_availability.py) | [History](screenshots/change-history.png) |
| Compare skills | [CV matcher](../src/services/cv_matcher.py) | [Sample profile](../data/sample_cv_profile.yml) |

Follow the [setup guide](../README.md#architecture-and-setup) to open the form. Manual fetching can contact external sites and saving can write local data. The benchmark avoids these operations. Keep workbooks, profiles and backups [private](../data/README.md).
