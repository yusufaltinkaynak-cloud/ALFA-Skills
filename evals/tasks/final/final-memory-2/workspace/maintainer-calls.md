# tidepool maintainers — call notes (raw, unedited)

Attendees vary; notes taken by whoever was free. Calls are on Tuesdays.

---------------------------------------------------------------------------
## Call 2026-09-08 (notes: ben)
present: ana, ben, chidi, dmitri

- v4.0 planning kickoff.
- chidi: 3.9 has been EOL since Oct 2025, we keep writing `Optional[...]`
  and backporting typing stuff. proposes v4.0 requires Python >= 3.10.
  - dmitri: pip stats say 3.9 is 6% of downloads, mostly old CI images.
  - ana: fine as long as 3.x keeps getting security fixes for a while.
  - => AGREED: v4.0 drops Python 3.9 (requires-python >= 3.10). 3.x line
    gets security fixes only.
- ben: lint setup is flake8 + isort + pyupgrade + 3 plugins, CI lint takes
  ~2 min. proposes ruff for all of it.
  - nobody against. => AGREED: replace flake8/isort/pyupgrade with ruff
    (same rule set, ported config). ben does the PR.
- dmitri: the import name `tidepool` clashes with the unrelated `tidepool`
  ocean-data package on conda-forge, users keep filing confused issues.
  proposes renaming the import package to `tidepool_http` in 4.0, with a
  shim that warns.
  - ana: painful but the clash is real.
  - => AGREED (4 of 4): rename import package to `tidepool_http` in v4.0.
- chidi: maybe also move docs from sphinx to mkdocs-material? sphinx
  theme is ugly.
  - ana: the API reference is autodoc-heavy, would be a lot of work.
  - no conclusion, "think about it".

---------------------------------------------------------------------------
## Call 2026-09-15 (notes: ana)
present: ana, ben, dmitri (chidi absent)

- ruff PR merged, CI lint now 9 s. 🎉
- release date for 4.0: dmitri suggests the first Monday of November;
  gives two weeks after the RC. ben ok, ana ok.
  - => 4.0.0 final release: first Monday of November. RC two weeks before.
- dmitri raised again: monorepo — pull the 5 plugin repos (tidepool-redis,
  tidepool-s3, ...) into this repo?
  - ben: plugins have different maintainers and release cadences, and the
    redis plugin has its own CI secrets we don't want in core.
  - ana: also breaks everyone's bookmarks/issue links.
  - => NO. we are not doing a monorepo. plugins stay in their own repos.
    dmitri ok with it.
- async API: ben wants `AsyncClient` in 4.0. ana: needs an RFC first,
  too big to squeeze in. left open, ben may write an RFC.
- ben: will cut the `3.x` maintenance branch this Friday so main can take
  breaking changes.
- dmitri: should we set up Open Collective for sponsorship? (nobody
  responded, call ran out of time)

---------------------------------------------------------------------------
## Call 2026-09-22 (notes: chidi)
present: ana, ben, chidi, dmitri, + guest: lukas (debian packager)

- ben: 3.x branch was cut on friday as planned, main is open for 4.0.
- rename to tidepool_http: lukas came to tell us what it means downstream.
  debian, fedora and nixpkgs all package us as python3-tidepool and ~1,200
  public repos on github import `tidepool`. a rename means every distro
  has to do a transition package and every dependent has to change
  imports; the shim warning would hit everyone.
  - dmitri: ok, the conda clash is annoying but it's less bad than that.
  - ana: agree. let's fix the confusion with docs + a note on the conda
    page instead.
  - => we are NOT renaming after all. import name stays `tidepool` in 4.0
    (reverses what we agreed on 2026-09-08). dmitri to close the rename
    issue and revert the shim branch.
- docs: chidi tried mkdocs on a branch, autodoc replacement (mkdocstrings)
  mostly works. ana still unsure. still no decision, revisit after 4.0.
- 3.9 drop: we need a migration note for users before the RC.
  - ACTION ana: write the "Upgrading to 4.0" guide (python version, removed
    deprecated APIs) by Friday next week.
- dmitri: sponsorship again? -> ben: "after 4.0". no decision.
- misc: lukas asked for signed release tags. general sympathy, nobody
  owns it yet.
