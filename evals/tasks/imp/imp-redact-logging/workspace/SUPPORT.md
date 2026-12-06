# Support

When something goes wrong we ask users to attach `support/app.log` to a public GitHub issue.
So the log must never contain user names, home folder paths or e-mail addresses.
Pass anything that can contain them through `privacy.scrub()` before you log it.
