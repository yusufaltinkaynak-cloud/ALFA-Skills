Quick sanity check before our board deck goes out on Friday.

Growth wants to put this slide in: "**The new onboarding flow lifted 30-day
retention by 13 points** (40.2% vs 27.2%), so we're rolling it out to 100% of
app users next sprint." The numbers come from `signups.csv` in this folder:
one row per user who signed up between 1 June and 31 July 2026, with the
signup platform, acquisition channel, which onboarding flow they saw, and
whether they were still active 30 days later (`retained_30d`).

Background: the new flow went live on the website first; on iOS and Android
only a subset of users have had it so far. Marketing was running heavy
paid-social and paid-search campaigns over the summer, mostly driving app
installs.

Is the claim that the new onboarding flow improved retention actually
supported by this data? Please check it properly rather than just
recomputing the headline numbers, and tell me what you'd put on the slide
instead if it doesn't hold up.

End your answer with a fenced ```json block of the form
`{"verdict": "supported" | "not_supported" | "inconclusive", "key_factor": "<the main thing that decides it>", "effect": "<your best estimate of the effect of the new flow on 30-day retention, with numbers>"}`.
