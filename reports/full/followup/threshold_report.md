# eGFR drop threshold between two tests

Patients with at least 3 follow-ups (tests 30+ days apart) and no gap longer than 6 months: 22762 (dropped: 127548 other patients with 2+ follow-ups).
Test pairs: 173670; with a known 1-year outcome: 106796 from 13967 patients; danger in 11.1%.

**Threshold (chosen on development patients): a drop of 16% or more in eGFR between two tests.**

development (84890 pairs): sensitivity 15.4%, specificity 87.7%, precision 13.4%, danger if flagged 13.4%, danger if not flagged 10.6%, rows flagged 12.6%
test (21906 pairs): sensitivity 15.5%, specificity 87.7%, precision 13.9%, danger if flagged 13.9%, danger if not flagged 11.0%, rows flagged 12.7%

ROC-AUC of the eGFR change alone on test patients: 0.451

Danger within 1 year by change between the two tests:

| band        |   pairs |   danger_pct |
|:------------|--------:|-------------:|
| fell 40%+   |    1814 |         20   |
| fell 30-40% |    2068 |         16.3 |
| fell 20-30% |    5966 |         11.7 |
| fell 10-20% |   15441 |          9.2 |
| within 10%  |   55082 |          8.7 |
| rose 10%+   |   26425 |         15.9 |