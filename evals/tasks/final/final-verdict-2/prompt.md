I'm the infection-prevention lead at a regional hospital group. Last year we
piloted a silver-foam wound dressing against our standard dressing for
post-operative wounds. The procurement committee meets next week and the
proposal in front of them says:

> "In the 2025 pilot, the silver-foam dressing reduced 30-day surgical-site
> infections (SSI) by roughly 40% compared with standard dressing. We
> recommend switching all three surgical wards."

The pilot data is in `ssi_pilot.csv` in this folder: one row per operated
patient with the operation week (1-52), ward, dressing used, age, diabetes
status, BMI and whether an SSI was diagnosed within 30 days. How the pilot
was run: in participating wards, patients operated in even-numbered weeks
got silver foam and odd-numbered weeks got standard dressing. Orthopaedics
and general surgery took part all year; cardiothoracic only joined the pilot
in week 24 and used standard dressing for everyone before that.

The committee has been burned before by numbers that fell apart under
scrutiny, so before I back this I'd like an independent check: does the data
actually support the claim that silver foam reduces SSI by roughly 40%?

End your answer with a fenced ```json block of the form
`{"verdict": "supported" | "not_supported" | "inconclusive", "key_factor": "<the main thing that decides it>", "effect": "<your best estimate of the effect, with numbers>"}`.
