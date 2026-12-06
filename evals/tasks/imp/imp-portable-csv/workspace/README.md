# Newsletter tools

Small scripts for the newsletter. They run every night on the office Windows PC
(Task Scheduler) and on our laptops.

- `contacts.py` reads the signup form's dump (`data/contacts.csv`, one row per person).
- The mailing tool imports the CSV files we give it. It expects the same columns and
  encoding as `data/contacts.csv`.

Our readers live all over Europe and Asia, so names come in many scripts.
