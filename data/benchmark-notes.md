# Port of Oakland monthly loaded imports

The CSV contains 57 verified monthly readings from January 2021 through December 2025. February 2023 through December 2025 is a continuous run of 35 observations. One observation represents one calendar month of inbound loaded containers handled at Oakland, measured in twenty-foot equivalent units (TEUs). An empty import, a loaded export and a vessel call are different measures. [Port statistics and historical workbooks](https://www.oaklandseaport.com/business/facts-figures)

`month` is the cargo month. `released_on` is a **documented public-by date** in California. Treat the reading as available after that date ends locally when the exact release time is unknown. A terminal, the Port’s monthly download, or another publisher may have reported a reading earlier. These data support a backtest using dated public reports. They cannot establish the exact instant a professional investor first knew a number.

## Provenance

For 43 months, the CSV links to the Port’s dated original news release. Values are transcribed as reported in that announcement. For example, the Port reported 70,140 loaded import TEUs for April 2023 in May 2023. Its April 2024 announcement compared against a revised 70,112. The CSV retains 70,140. [May 2023 announcement](https://www.portofoakland.com/port-of-oakland-april-container-volume-climbs-second-month-in-a-row) · [May 2024 announcement](https://www.portofoakland.com/port-of-oakland-april-container-volume-continues-growth-trend)

For fourteen months, the cited contemporaneous publication establishes when its **exact value** was already public. The 2021 figures are the contemporaneous reported vintages. For 2022 onward, each fallback figure also matches the Port’s own series. The Port's later historical table provides a cross-check. The exact value and date both come from the contemporaneous publication. [Official historical cross-check, monthly tables for 2022–25](https://www.oaklandseaport.com/wp-content/uploads/2026/11/Website-TEUs-2026-Updated_110626.pdf)

| Cargo month | Evidence for dated availability | Port corroboration |
| --- | --- | --- |
| January, May, June, July, September, November and December 2021 | Dated PMSA inbound loaded tables linked in the CSV. Each report displays its publication day. | [Port historic data](https://www.oaklandseaport.com/business/facts-figures) |
| February 2022 | PMSA, April 20, 2022, inbound loaded table | [Port comparison](https://www.portofoakland.com/port-of-oakland-february-container-volume-declined) |
| April 2022 | PMSA, June 22, 2022, inbound loaded table | [Port comparison](https://www.portofoakland.com/port-of-oakland-april-container-volume-climbs-second-month-in-a-row) |
| November 2022 | gCaptain, December 28, 2022, quoting the Port’s result | [Port’s December 2022 newsletter, p. 5](https://www.portofoakland.com/wp-content/uploads/bsk-pdf-manager/2024/06/maritime_december_10-FINAL.pdf#page=5) |
| October 2023 | Supply Chain Dive, November 21, 2023, reporting on the Port’s emailed release | [Port comparison](https://www.portofoakland.com/port-of-oakland-import-volume-approaches-pre-pandemic-level) |
| December 2024 | PMSA, February 20, 2025, inbound loaded table | Port historical table, p. 3 |
| February 2025 | PMSA, April 17, 2025, inbound loaded table | Port historical table, p. 4 |
| December 2025 | PMSA, February 26, 2026, inbound loaded table | Port historical table, p. 4 |

PMSA is the Pacific Merchant Shipping Association. Its linked reports include multiple tables. Select the **inbound loaded** table for the specific month. The publication date is visible beneath the report heading, and the page metadata includes the year. Figures are unadjusted monthly TEUs. A fixed lag or the port's current series substituted at older dates would change the experiment.

## Missing target months

- **October 2021.** The [contemporaneous PMSA table](https://www.pmsaship.com/maritime-insights-blog/october2021teus) gives 69,147 inbound loaded TEUs. The Port subsequently gave 74,438 for that month. The archive omits the disputed figure. [Port comparison](https://www.portofoakland.com/cargo-volume)
- **March 2022.** The April 20 Port announcement gives the percentage change. A later Port release gives 94,271 TEUs. The PMSA webpage headed March 2022 displays the April reading of 84,303. A dated contemporaneous March figure could not be verified. [Original Port release](https://www.portofoakland.com/port-of-oakland-cargo-volume-dropped-but-outlook-better) · [PMSA page](https://www.pmsaship.com/maritime-insights-blog/march2022teus)
- **January 2023.** The Port’s March 2023 newsletter gives 66,637 TEUs without a publication day. The March 22 PMSA table gives 61,076. An exact vintage with a verifiable contemporary day is needed to resolve the discrepancy. [Port’s March 2023 newsletter, p. 3](https://www.portofoakland.com/wp-content/uploads/bsk-pdf-manager/2024/06/2023_maritime_march_FINAL2.pdf#page=3) · [PMSA page](https://www.pmsaship.com/maritime-insights-blog/january2023teus)

A cargo month can have an available historical observation yet lack a dated vintage suitable for forecasting. Keep these target months missing. To extend the file, capture the cargo month, exact inbound loaded TEUs, publication date and source URL for each new row.

## What this benchmark measures

Oakland handles containerized trade for Northern California. Some containers move by rail, travel on other roads, or stay in the Bay Area. I-5 also carries domestic, agricultural, export and empty trucks. Port throughput measures completed movements. It is a proxy for regional freight activity, with no direct measurement of unfilled demand, cargo value, carrier revenue or investment returns.
