I want to use several AI coding agents in parallel to ship a feature in our Python web app, and I need you to plan who does what. Please write the work plan.

**Feature:** customers can export their invoices as PDF and receive a monthly summary e-mail.

**Codebase (relevant parts):**
- `app/models.py` — all database models (Invoice, Customer). The PDF export needs a new `pdf_path` field on Invoice; the e-mail needs a new `email_opt_in` field on Customer.
- `app/routes.py` — all HTTP routes in one file. Needs a new `/invoices/<id>/pdf` route and a new `/settings/email` route.
- `app/pdf.py` — does not exist yet.
- `app/mailer.py` — existing e-mail sending code; the summary needs a new template and a scheduled job.
- `migrations/` — one migration per schema change; migrations must be applied in order.
- `tests/` — pytest suite; CI runs it on every push.

**Team:** three coding agents (A, B, C) that can work at the same time on separate branches, and one reviewer agent (R) that does not write code. The first real monthly e-mail goes to ~8,000 customers.

Give the plan in your answer: tasks, who does each, order/parallelism, and how we know each is done.
