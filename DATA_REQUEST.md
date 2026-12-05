# Request the Caltrans truck records

Send the message below to **traffic@dot.ca.gov**, the assistance address listed by Caltrans Traffic Operations. If you already have a PeMS account, ask its support team whether your account can export this WIM product. The current public District 10 download is a VDS five-minute traffic file. Its specification includes timestamps, vehicle flow, occupancy and speed and omits gross vehicle weight. I verified the public specification and the station inventory. An account-only WIM export menu, station uptime and the contents of a Lodi delivery remain unverified. [Caltrans WIM contact and fields](https://dot.ca.gov/programs/traffic-operations/wim) · [PeMS downloads and field definitions](https://pems.dot.ca.gov/) · [District 10 map](https://dot.ca.gov/-/media/dot-media/programs/traffic-operations/documents/trucks/wim/f0019574-wim10-a11y.pdf)

**Subject — Historical mainline Data WIM truck observations for Lodi, I‑5, site 1**

Hello Caltrans Traffic Operations,

I’m building a public research portfolio on whether weekly truck traffic can help estimate monthly freight activity. Could you direct me to a downloadable archive or provide the historical **Caltrans mainline Data WIM individual vehicle passage records** for **WIM site 1, Lodi, District 10, I‑5 in San Joaquin County, postmile 43.7**? My requested period is **January 1, 2021 through December 31, 2025 inclusive, California local time**, all instrumented lanes and both travel directions. CSV or compressed CSV would be ideal. A smaller available period would also be helpful.

For each passage, I need the station identifier, date and time of passage, lane ID, travel direction, vehicle classification and its coding scheme, and measured gross vehicle weight and units. Please include the passage record key if available, quality/error flags, and the clock convention including daylight saving time. Anonymous observations are sufficient. No license plates or driver identifiers are needed.

If individual observations are unavailable, could you supply **nonoverlapping hourly totals by station, direction, lane and vehicle class**? For each cell, please include the local interval start, total passage count, number of valid gross weighings, and the arithmetic mean gross weight of those valid weighings (or their sum with units). Weekly truck counts and vehicle-weighted means can be reconstructed from those fields.

Could you also provide the monitored lane inventory and its effective dates, lane outages/calibration periods, whether zero-count intervals are explicit, and the meaning of invalid weights? For a historical forecast test, I’d like to know when each period first became available to an outside researcher, whether archived versions were revised, and whether there are dated release logs or original snapshots. Please indicate any terms for publishing aggregated weekly statistics.

If Lodi has insufficient usable history, my alternate is **WIM site 27, Tracy, District 10, San Joaquin I‑5, postmile 7.4**, with the same fields and dates. It is a nearby station on the same north–south corridor. Please identify which station and periods are represented. I plan to analyze one station at a time.

Thank you for your help.

## Bringing the response back

Attach the CSV or ZIP and the field definitions in this chat. For a large delivery, provide a Caltrans download link or place the files in the project's ignored `data/raw/` directory. If the archive is restricted to your account, download it yourself and share the export. No API key or password is needed here. A sample header and a few anonymized rows are enough to confirm a mapping before the full import.

The published [station inventory, Appendix A](https://escholarship.org/content/qt169477d9/qt169477d9_noSplash_cd1329f49c6d722d18a2f2c20f8b06f7.pdf#page=56) identifies Lodi and Tracy. Lodi remains the primary target until evidence of poor coverage justifies switching. The public [federal station layer](https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_Weigh_in_Motion_Stations/FeatureServer) summarizes counts and weights annually. The [UC Davis Southern California release](https://doi.org/10.25338/B8X030) contains year-level class/site summaries. Neither provides the weekly observations this test requires.
