# MIMIC-IV v2.2 — Dataset Processing Reference

## 1. Dataset identity and scope

- **Dataset:** Medical Information Mart for Intensive Care IV (MIMIC-IV)
- **Version covered here:** **v2.2 only**
- **Version-specific DOI:** https://doi.org/10.13026/6mm1-ek67
- **Official PhysioNet release:** https://physionet.org/content/mimiciv/2.2/
- **Release date:** 6 January 2023
- **Institution:** Beth Israel Deaconess Medical Center (BIDMC), Boston, Massachusetts, USA
- **Source systems:** Hospital-wide electronic health record (EHR) and the MetaVision (iMDSoft) clinical information system used in the ICU
- **Data coverage:** Hospital and emergency department/ICU-related records from 2008–2019, subject to table-specific coverage and inclusion rules
- **Format:** Character-based comma-delimited files; distributed table files are commonly provided as compressed CSV files
- **Organization:** Two principal modules, `hosp` and `icu`
- **Access:** Credentialed PhysioNet access; required training and a signed Data Use Agreement (DUA) are required
- **Dataset license/access terms:** PhysioNet Credentialed Health Data License 1.5.0

MIMIC-IV is a retrospective, de-identified EHR dataset. Records reflect routine clinical documentation, not a uniformly sampled or fully cleaned research cohort. Values that appear implausible may be present and should be assessed using table definitions and clinical context.

### v2.2 headline counts

The v2.2 release page reports the following counts after excluding the held-out test set:

| Table/entity | Count reported for v2.2 |
|---|---:|
| `patients` | 299,712 |
| `admissions` | 431,231 |
| `icustays` | 73,181 |

These are release-page headline counts, not substitutes for counting the exact files available in a local demo or subset. A demo dataset may contain only a fraction of the full release.

## 2. Modules and complete core table inventory

The core v2.2 dataset comprises hospital-wide and ICU tables. The table names below follow the official module documentation. Consult each linked page for its authoritative full field list, PostgreSQL data types, and table-specific caveats.

### 2.1 `hosp` module

Source: hospital-wide EHR. Most measurements are associated with hospital care, but some tables contain records outside an inpatient admission, including certain laboratory or outpatient measurements.

| Table | Purpose | Official schema |
|---|---|---|
| `admissions` | Hospital admission, discharge, admission type, location and encounter-level demographics | https://mimic.mit.edu/docs/iv/modules/hosp/admissions.html |
| `patients` | Patient-level sex, age-anchor fields and death date | https://mimic.mit.edu/docs/iv/modules/hosp/patients.html |
| `transfers` | Physical locations and movements within the hospital | https://mimic.mit.edu/docs/iv/modules/hosp/transfers.html |
| `labevents` | Laboratory results, timestamps, units, flags and comments | https://mimic.mit.edu/docs/iv/modules/hosp/labevents.html |
| `d_labitems` | Dictionary of laboratory item identifiers | https://mimic.mit.edu/docs/iv/modules/hosp/d_labitems.html |
| `microbiologyevents` | Microbiology tests, specimens, organisms and antimicrobial-related data | https://mimic.mit.edu/docs/iv/modules/hosp/microbiologyevents.html |
| `diagnoses_icd` | Billed ICD-9/ICD-10 diagnoses per hospitalization | https://mimic.mit.edu/docs/iv/modules/hosp/diagnoses_icd.html |
| `d_icd_diagnoses` | ICD diagnosis descriptions | https://mimic.mit.edu/docs/iv/modules/hosp/d_icd_diagnoses.html |
| `procedures_icd` | Billed ICD procedure codes | https://mimic.mit.edu/docs/iv/modules/hosp/procedures_icd.html |
| `d_icd_procedures` | ICD procedure descriptions | https://mimic.mit.edu/docs/iv/modules/hosp/d_icd_procedures.html |
| `drgcodes` | Diagnosis-related group billing codes | https://mimic.mit.edu/docs/iv/modules/hosp/drgcodes.html |
| `hcpcsevents` | Billed healthcare procedure/service events | https://mimic.mit.edu/docs/iv/modules/hosp/hcpcsevents.html |
| `d_hcpcs` | HCPCS code descriptions | https://mimic.mit.edu/docs/iv/modules/hosp/d_hcpcs.html |
| `prescriptions` | Medication prescription records | https://mimic.mit.edu/docs/iv/modules/hosp/prescriptions.html |
| `pharmacy` | Pharmacy/formulary and prescription-related details | https://mimic.mit.edu/docs/iv/modules/hosp/pharmacy.html |
| `emar` | Electronic medication administration records | https://mimic.mit.edu/docs/iv/modules/hosp/emar.html |
| `emar_detail` | Additional details associated with eMAR administrations | https://mimic.mit.edu/docs/iv/modules/hosp/emar_detail.html |
| `poe` | Provider order entry records | https://mimic.mit.edu/docs/iv/modules/hosp/poe.html |
| `poe_detail` | Supplementary provider-order details | https://mimic.mit.edu/docs/iv/modules/hosp/poe_detail.html |
| `provider` | De-identified provider identifier dictionary | https://mimic.mit.edu/docs/iv/modules/hosp/provider.html |
| `services` | Hospital clinical service assignments | https://mimic.mit.edu/docs/iv/modules/hosp/services.html |
| `omr` | Selected online medical record measurements | https://mimic.mit.edu/docs/iv/modules/hosp/omr.html |

### 2.2 `icu` module

Source: MetaVision ICU information system. The module uses a star-like structure: `icustays` defines ICU stays, while `d_items` defines clinical concepts referenced by event tables.

| Table | Purpose | Official schema |
|---|---|---|
| `icustays` | ICU stay identifiers, care units, start/end times and length of stay | https://mimic.mit.edu/docs/iv/modules/icu/icustays.html |
| `d_items` | Dictionary for ICU `itemid` values | https://mimic.mit.edu/docs/iv/modules/icu/d_items.html |
| `chartevents` | Charted clinical measurements and observations | https://mimic.mit.edu/docs/iv/modules/icu/chartevents.html |
| `datetimesevents` | Events/measurements whose values are dates or times | https://mimic.mit.edu/docs/iv/modules/icu/datetimesevents.html |
| `inputevents` | Intravenous infusions and other administered inputs | https://mimic.mit.edu/docs/iv/modules/icu/inputevents.html |
| `ingredientevents` | Ingredients associated with ICU input administrations | https://mimic.mit.edu/docs/iv/modules/icu/ingredientevents.html |
| `outputevents` | Patient outputs, including urine and drainage | https://mimic.mit.edu/docs/iv/modules/icu/outputevents.html |
| `procedureevents` | ICU procedure-related records | https://mimic.mit.edu/docs/iv/modules/icu/procedureevents.html |
| `caregiver` | De-identified caregiver identifiers used in ICU records | https://mimic.mit.edu/docs/iv/modules/icu/caregiver.html |

## 3. Core identifiers, schema fields and relationships

### 3.1 Identifiers

| Identifier | Meaning | Processing note |
|---|---|---|
| `subject_id` | Unique patient identifier | Patient-level key; the same patient can have multiple admissions and stays |
| `hadm_id` | Hospital admission identifier | Encounter-level key; can be null in some event/transfer records |
| `stay_id` | Generated ICU stay identifier | Used to associate ICU event rows with `icustays` |
| `transfer_id` | Physical location transfer identifier | Used in `transfers`; not interchangeable with `stay_id` |
| `itemid` | Clinical measurement/concept identifier | Interpret through `d_items` for ICU data or `d_labitems` for laboratory data |
| `icd_code` | Diagnosis or procedure code | Pair with `icd_version` for dictionary joins |
| `caregiver_id` | De-identified ICU caregiver/documenter identifier | Added to ICU event tables in v2.2 |
| `provider_id` and table-specific provider fields | De-identified hospital provider identifiers | Added to multiple hospital tables in v2.2; link to `provider` where applicable |

### 3.2 Important table fields

#### `patients`

| Column | PostgreSQL type | Meaning |
|---|---|---|
| `subject_id` | `INTEGER NOT NULL` | Patient identifier; primary key |
| `gender` | `VARCHAR(1) NOT NULL` | Recorded sex/gender field |
| `anchor_age` | `INTEGER NOT NULL` | Age associated with the patient anchor year |
| `anchor_year` | `INTEGER NOT NULL` | De-identified shifted year |
| `anchor_year_group` | `VARCHAR(255) NOT NULL` | Approximate original three-year period |
| `dod` | `TIMESTAMP(0)` | Date of death where available and not censored |

#### `admissions`

| Column | PostgreSQL type | Meaning |
|---|---|---|
| `subject_id` | `INTEGER NOT NULL` | Patient identifier |
| `hadm_id` | `INTEGER NOT NULL` | Hospital admission identifier; unique per admission |
| `admittime` | `TIMESTAMP NOT NULL` | Hospital admission time |
| `dischtime` | `TIMESTAMP` | Hospital discharge time |
| `deathtime` | `TIMESTAMP` | In-hospital death time, where applicable |
| `admission_type` | `VARCHAR(40) NOT NULL` | Admission category |
| `admit_provider_id` | `VARCHAR(10)` | Admitting provider identifier; introduced in v2.2 |
| `admission_location` | `VARCHAR(60)` | Location/source before hospital admission |
| `discharge_location` | `VARCHAR(60)` | Discharge disposition |
| `insurance` | `VARCHAR(255)` | Insurance category recorded for this admission |
| `language` | `VARCHAR(10)` | Language field |
| `marital_status` | `VARCHAR(30)` | Marital status field |
| `race` | `VARCHAR(80)` | Race field |
| `edregtime` | `TIMESTAMP` | Emergency department registration time, when applicable |
| `edouttime` | `TIMESTAMP` | Emergency department departure time, when applicable |
| `hospital_expire_flag` | `SMALLINT` | In-hospital death indicator |

#### `transfers`

| Column | PostgreSQL type | Meaning |
|---|---|---|
| `subject_id` | `INTEGER NOT NULL` | Patient identifier |
| `hadm_id` | `INTEGER` | Hospital admission identifier; may be null |
| `transfer_id` | `INTEGER NOT NULL` | Physical location transfer identifier |
| `eventtype` | `VARCHAR(10)` | Transfer event type |
| `careunit` | `VARCHAR(255)` | Care unit/location |
| `intime` | `TIMESTAMP(0)` | Entry time for the location |
| `outtime` | `TIMESTAMP(0)` | Exit time for the location |

#### `icustays`

| Column | Type | Meaning |
|---|---|---|
| `subject_id` | Integer | Patient identifier |
| `hadm_id` | Integer | Hospital admission identifier |
| `stay_id` | Integer | Generated ICU stay identifier |
| `first_careunit` | `VARCHAR(20)` | First ICU care unit |
| `last_careunit` | `VARCHAR(20)` | Last ICU care unit |
| `intime` | `TIMESTAMP(0)` | ICU entry time |
| `outtime` | `TIMESTAMP(0)` | ICU exit time |
| `los` | Double precision | Length of stay in days |

#### `labevents`

Key fields include `labevent_id`, `subject_id`, `hadm_id`, `specimen_id`, `itemid`, `order_provider_id`, `charttime`, `storetime`, `value`, `valuenum`, `valueuom`, `ref_range_lower`, `ref_range_upper`, `flag`, `priority`, and `comments`. Exact data types and nullability should be taken from the official schema.

#### `chartevents`

Key fields include `subject_id`, `hadm_id`, `stay_id`, `caregiver_id`, `charttime`, `storetime`, `itemid`, `value`, `valuenum`, `valueuom`, and `warning`. The `caregiver_id` field is part of the v2.2 schema.

#### `diagnoses_icd` and ICD dictionaries

- `diagnoses_icd` associates hospitalizations with billed diagnosis codes.
- `d_icd_diagnoses` defines diagnosis descriptions.
- Join the diagnosis table to its dictionary using both `icd_code` and `icd_version`.
- Apply the same code-plus-version principle to `procedures_icd` and `d_icd_procedures`.

### 3.3 Join relationships

| From | To | Join key |
|---|---|---|
| `patients` | `admissions` | `subject_id` |
| `patients` | `transfers` | `subject_id` |
| `admissions` | `transfers` | `hadm_id` |
| `admissions` | `diagnoses_icd` | `hadm_id` |
| `admissions` | `icustays` | `hadm_id` |
| `patients` | `icustays` | `subject_id` |
| ICU event tables | `icustays` | `stay_id` |
| ICU event tables | `d_items` | `itemid` |
| `labevents` | `d_labitems` | `itemid` |
| `diagnoses_icd` | `d_icd_diagnoses` | `icd_code`, `icd_version` |
| `procedures_icd` | `d_icd_procedures` | `icd_code`, `icd_version` |
| ICU event tables | `caregiver` | `caregiver_id` |
| Tables containing hospital `provider_id` fields | `provider` | `provider_id`, where applicable |

A join can multiply rows when both sides are one-to-many. Preserve the row grain of each table, and aggregate event-level tables before joining if the intended output is one row per patient, admission or ICU stay.

## 4. De-identification, temporal fields and clinical-data semantics

### 4.1 Date shifting

- Dates and times are shifted into a future period, generally between 2100 and 2200.
- A single patient-specific date shift is applied per `subject_id`.
- Relative intervals and within-patient ordering are designed to remain consistent.
- Shifted calendar years must not be compared across different patients as if they represented a shared real calendar.
- `anchor_year` and `anchor_year_group` provide an approximate mapping to the original care period. For v2.2 the anchor-year groups cover 2008–2019.
- `anchor_age` is set to 91 for patients older than 89 in the anchor year.

### 4.2 Death-date handling

- `patients.dod` can incorporate hospital and state death records.
- Death dates more than one year after the patient's last hospital discharge are censored as part of de-identification.
- A null `dod` must not automatically be interpreted as proof that the patient survived indefinitely; it may indicate that no eligible death record is present or that follow-up was censored.

### 4.3 Time columns

- `charttime` generally indicates the time associated with the clinical observation.
- `storetime` indicates when data were entered, stored, or made available in the system.
- Admission, discharge, emergency-department, transfer, and ICU timestamps describe different operational intervals. Do not treat them as equivalent.
- Some clinical events occur outside administrative admission/discharge times or have missing encounter identifiers; handle these according to table-specific documentation.

### 4.4 Numeric values, units and dictionaries

- `value` may contain text even when a measurement is conceptually numeric.
- `valuenum` holds a numeric representation when available; it can be null for non-numeric values.
- `valueuom` identifies the recorded unit where applicable.
- Keep raw values and units until parsing and unit-standardization rules have been validated.
- Use the associated dictionary table to decode `itemid` values; numeric identifiers do not inherently encode their clinical meaning.
- Laboratory values may appear in both `labevents` and `chartevents`. The documentation recommends treating `labevents` as the reference when duplicated laboratory results disagree.

## 5. Preprocessing and data-integrity requirements

### 5.1 File ingestion

- Record the release version as v2.2 and preserve original file names.
- Read CSV data with explicit schema-aware type handling where possible.
- Preserve identifiers as integer/string identifiers rather than converting them to floating-point values.
- Parse timestamps consistently and preserve nulls.
- Keep a record of input row counts, column counts, data types, and file checksums if reproducibility is required.

### 5.2 Missingness and plausibility

- Distinguish null values from numeric zero, empty strings and documented text values.
- Measure missingness by table and column before imputation.
- Do not assume that absent observations imply a normal result or absence of disease.
- Inspect suspicious values rather than deleting them automatically; the source reflects routine clinical systems and may contain implausible values.

### 5.3 Duplicate handling and row grain

- Do not blindly deduplicate event tables based only on `subject_id`, `hadm_id`, `stay_id`, `itemid` or timestamp.
- Repeated measurements can be valid and clinically meaningful.
- Use documented event identifiers and table definitions to establish the correct uniqueness constraint.
- Check row counts before and after joins to detect unintended row multiplication.

### 5.4 Encounter alignment

- Do not require a non-null `hadm_id` for every row in every table.
- The v2.2 release corrected a subset of `emar` rows for which `hadm_id` had been missing despite an association with a hospitalization. These records could fall outside administrative admission/discharge times but were still considered associated with the hospitalization in the raw data.
- Use `stay_id` to link ICU event data to an ICU stay; use `hadm_id` for hospitalization-level linkage.
- `icustays` is derived from `transfers`; it is not simply equivalent to one row in `transfers`.

### 5.5 Leakage and analysis cutoffs

- For time-dependent processing, define the index time and allowable observation window before creating features.
- Remove information recorded after the prediction cutoff if the task is prospective prediction.
- Derive outcomes independently from predictors and document the time relationship between the two.
- Split data at patient level when evaluating generalization to unseen patients, unless the study design explicitly requires another strategy.

### 5.6 v2.2-specific changes to account for

The v2.2 release was published on 6 January 2023. Changes relevant to processing include:

- The `caregiver` table was added to the ICU module.
- `caregiver_id` was added to `chartevents`, `datetimesevents`, `ingredientevents`, `inputevents`, `outputevents`, and `procedureevents`.
- The `provider` table was added to the hospital module.
- `admit_provider_id` was added to `admissions`.
- `enter_provider_id` was added to `emar`.
- `order_provider_id` was added to `labevents`, `microbiologyevents`, `poe` and `prescriptions`.
- Missing `hadm_id` values were corrected for a subset of `emar` rows associated with hospitalizations.
- The set of `subject_id` values held out from earlier versions was updated; v2.2 headline counts reflect the released dataset after removing the test set.

When processing a demo subset, derive actual row counts and category distributions from the files supplied. Do not assume that a demo has the full v2.2 cohort size.

---

## Official references

1. **MIMIC-IV v2.2 release page:** https://physionet.org/content/mimiciv/2.2/
2. **MIMIC-IV module documentation:** https://mimic.mit.edu/docs/iv/modules/
3. **MIMIC Code Repository:** https://github.com/MIT-LCP/mimic-code/
4. **Original dataset paper:** Johnson et al., *MIMIC-IV, a freely accessible electronic health record dataset*, Scientific Data (2023). https://doi.org/10.1038/s41597-022-01899-x

**Data access note:** The complete release requires PhysioNet credentialing, required training, and acceptance of the version-specific Data Use Agreement. Derived data must be handled according to the source dataset’s access and sharing restrictions.
