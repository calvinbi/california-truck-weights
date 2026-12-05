# Can California Truck Weights Predict Freight Demand?

[Open the interactive research site](https://california-truck-weights-freight-demand.glitteringhorn1.chatgpt.site)

A public-data research portfolio for investment research and FP&A. The question is whether last week’s truck weights improve a forecast of monthly loaded imports at the Port of Oakland beyond the latest published port reading and truck counts. This is a test of regional freight activity. Converting it to a revenue forecast or a trading signal would require a separate test.

**Current status.** Dated Oakland observations power the interactive chart. The public PeMS upgrade page lists five-minute VDS files without gross vehicle weight. Caltrans documents the WIM measurement fields, and its District 10 inventory identifies Lodi. Station-level historical passages, coverage and public availability dates await a manual export. There are no empirical truck results or model errors yet. [Caltrans request and access findings](DATA_REQUEST.md) · [Benchmark provenance](data/benchmark-notes.md)

## View and reproduce

Open the [introduction](dist/index.html) and select **Read the research** to reach the [report](dist/research.html). Keep both HTML files together when sharing offline. Each embeds its own assets. The report includes the port-release replay, an interactive chart with a month selector, and the public analysis data. The side-profile truck moves slightly as you scroll and stays still when reduced motion is enabled. To serve it locally, use Python 3.12 on a system with a timezone database.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py
python -m unittest discover -s tests -v
python -m http.server 3000 --directory dist
```

Visit `http://localhost:3000/`. The default run regenerates the checked-in pending site from the audited public benchmark. Each row of [oakland.csv](data/oakland.csv) identifies the period, the documented publication date, loaded import TEUs and the source. Readings from later revised historical tables must not be substituted at earlier release dates. [Port statistics](https://www.oaklandseaport.com/business/facts-figures)

## Import a station export

Use one consistent record layout, weight unit and clock convention per run. The default station is Lodi (1). Use `--station 27` only for a Tracy export after documenting Lodi’s coverage problem. Multiple disjoint CSV or CSV.gz files are streamed in blocks of 100,000 rows. Extract ZIP archives first. Raw files belong in the ignored directory `data/raw/`.

| Canonical column | Interpretation |
| --- | --- |
| timestamp | Passage time or inclusive start of the one-hour cell. ISO 8601 with a UTC offset is preferred. Naive timestamps mean California civil time. Supply an offset for the repeated fall hour. Convert standard-time-only source clocks before import. |
| station_id | Caltrans WIM ID. Leading zeros are accepted. Resolve any alternative provider IDs with the station metadata. |
| direction, lane | North or south as N/S or NB/SB, and the source lane ID. |
| vehicle_class | Integer FHWA 13-class code after applying the provider’s documented crosswalk. Only 5–13 count as trucks. Review unknowns and mixed/unclassified codes before import. |
| gross_weight | Measured gross weight per vehicle or arithmetic mean across valid weighings in the hourly cell. Specify `--unit lb` or `kg`. If given total gross mass, divide by the number of valid weighings first. |
| record_id | Optional unique passage key across the import. Repeated keys are rejected. With no key, verify file boundaries and uniqueness upstream. |
| truck_count, weighed_count | **Hourly format only.** Both required. Include zero-volume cells when the sensor explicitly reported them. Missing intervals must remain missing. |

Use documented sensor quality flags to blank invalid passage weights while preserving the passage count. Apply documented invalid-observation flags before import. In hourly data the two count fields must already reflect those QC rules. An unflagged positive finite weight is treated as valid, including unusually heavy readings. The importer reports excluded class rows and missing-ID counts. Invalid individual weights stay in the passage count and drop out of the average.

If headers differ, supply a JSON mapping from source headers to the names above, e.g. `{"WIM Site":"station_id","Gross Vehicle Weight":"gross_weight"}`. Class codes, lane configuration changes and weight units must be checked against the delivery. Run a stable lane-inventory period on its own when the instrumentation changes.

```sh
# Basic descriptive run after confirming units and mapping the actual export
python analyze.py --wim data/raw/lodi*.csv.gz --station 1 --unit lb \
  --mapping data/raw/columns.json

# Add timing evidence and the actual expected lanes; these lane IDs are illustrative
python analyze.py --wim data/raw/lodi*.csv.gz --station 1 --unit lb \
  --mapping data/raw/columns.json --lanes N:1 N:2 S:1 S:2 \
  --availability data/raw/weekly-availability.csv --holdout-start 2025-01
```

The optional availability CSV has columns `week,available_on,source`. Each Monday key identifies a **complete week of records exactly as used**, with the date that version was accessible to outside researchers and a reference to the archive, release log or documented schedule. A retrospective download date establishes availability only from that date. A historical delivery containing subsequent corrections cannot be backdated to the first release. When evidence is unavailable, run the descriptive analysis alone. No commercial API is required.

## Weekly analysis

Python calculates local Monday–Sunday weeks, counts qualifying passages, and divides summed gross weight by valid weighings. It aggregates hourly means using their valid observation counts. Missing weeks remain gaps. Partial weeks remain labeled as observed counts in the chart. No missing readings are imputed. The full results, including weekly quality metrics, audit counts and forecast-by-forecast inputs, are in [analysis.json](dist/analysis.json).

For candidate comparisons, each reporting lane must have observations on seven days and at least 95% of the possible local-week hours (167, 168 or 169), and at least 95% of truck records must have valid weights. Detectable activity is an imperfect uptime proxy. Service interruptions inside an observed hour may still change counts. With a supplied inventory, entirely missing lanes fail. Without one, only equal observed lane sets are compared and unknown coverage is disclosed. Missing stretches at the edges of the delivered file cannot establish zero traffic.

Among adjacent qualifying weeks with opposite signs, select the pair maximizing the sum of absolute percentage changes in count and mean weight. Ties go to the earliest pair. For vehicle class and direction separately, reweight the later week’s group mean weights using the earlier week’s shares of valid weighings. Compare those adjusted changes with the observed one. If a previously present group disappears, its adjusted comparison is unavailable. These checks describe possible explanations and cannot identify a causal effect.

## Forecast design

- **Target and origin.** One estimate of the current calendar month’s loaded Oakland import TEUs, at close of the last Tuesday strictly before month-end. Inputs come from the week ending the preceding Sunday. Oakland serves Northern California, but I‑5 also carries domestic traffic and agricultural exports. Containers may use other highways or rail. GVW includes truck and trailer tare weight.
- **Information set.** The previous calendar month’s reading must already have been published, making the target the next monthly observation. If a publication is late or missing, skip the origin. Use dated contemporaneous readings and known-as-of weekly files. Check source and release dates separately for each supervised training label.
- **Models.** Persistence repeats the latest released reading. Two nested least-squares models predict a correction to persistence, first with count and then with count plus mean weight. Inputs are centered and scaled within each expanding training window. Corrections have no intercept, so an average signal returns the baseline forecast. The experiment uses no random split, future normalization or tuned hyperparameters.
- **Evaluation.** January–December 2025 is the preselected holdout. Require 24 eligible target months with known outcomes before its first scheduled origin and at least nine evaluable holdout months. All models score the exact same months. Report mean absolute error and root mean squared error in TEUs. The JSON lists skipped holdout months and every scored prediction. The thresholds are project design choices. A short sample, structural breaks and seasonality limit generalization.
- **Next evidence.** Request the 2021–2025 Lodi data and its availability history. The verified release dates currently make 8 of 12 holdout months possible before checking WIM coverage. One more contemporaneous release by its forecast cutoff would reach the nine-month minimum. For example, evidence that August 2025 loaded imports were public by September 23 would qualify September. The cited Port release is dated September 24. A short station export can still support the weekly charts and mix diagnostics. A complete test needs at least 24 earlier matched outcomes plus nine matched months in the common 12-month holdout.

The tests construct temporary artificial observations to exercise DST, gaps, invalid weights, duplicate keys, mix shifts, late releases and real-time holdout selection. Production outputs use only the cited public benchmark and a supplied real station export.

## Source files

- [Python entry point](analyze.py), [weekly aggregation](src/wim.py), [forecast evaluation](src/forecast.py)
- [Introduction](site/page.html), [research template](site/research.html), [chart interactions](site/chart.js), [styles](site/style.css)
- [Higgsfield 3D scene](https://higgsfield.ai/3d-jutsu/1587c9d0-d481-4289-a25e-80cd000cbdea) · [Downloadable truck model](site/assets/truck.glb) · [Data request](DATA_REQUEST.md)

## Illustration and investment example

The red side profile is an orthographic render of the original Higgsfield truck model. The July 2025 replay compares a carry-forward estimate using the June figure with the dated July report. A separate table shows how a hypothetical 5% change in pickup volume would affect $20 million in exposed monthly revenue at constant prices and market share.

The checked-in WebP is sufficient for a normal build. To regenerate the illustration from the GLB, use Blender 4.3+ and Python with Pillow from the project root.

```sh
blender -b --python-exit-code 1 -P site/render_profile.py -- /tmp/freight-profile.png
python site/render_profile.py /tmp/freight-profile.png
python analyze.py
```

The site embeds [Big Shoulders](https://github.com/google/fonts/tree/main/ofl/bigshoulders) for headlines and [Instrument Sans](https://github.com/google/fonts/tree/main/ofl/instrumentsans) for body text and data. Their [Big Shoulders license](site/assets/Big-Shoulders-OFL.txt) and [Instrument Sans license](site/assets/Instrument-Sans-OFL.txt) are included in the source download. Design review used [Impeccable](https://github.com/pbakaus/impeccable), [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), and [Unslop](https://github.com/heydamir/unslop).
