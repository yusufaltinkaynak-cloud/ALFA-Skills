I run a group of 9 rural veterinary practices in the Scottish Highlands and
islands. We currently keep patient records in a mix of paper cards and an
ancient Access database at each practice. I want to replace that with one
proper system and I need you to recommend an architecture I can hand to the
developer who will build it. I've had two agencies pitch me already: one
wants a cloud SaaS built on microservices with Kubernetes and a React SPA,
the other wants to sell us a hosted multi-tenant product. I'm not convinced
either fits us.

What the system has to do
- Patient (animal) and owner records, consultation notes, vaccinations,
  prescriptions, and attachments (x-rays and photos).
- Appointment diary per practice.
- A vet working at one practice must be able to look up an animal that was
  seen at another practice (we share locums and farm clients move herds).
- Monthly reports for the controlled-drugs register.

Hard constraints (non-negotiable)
1. Several practices have very poor connectivity: 4G only, and the line is
   routinely down for a whole day or more after storms. Each practice must
   keep working fully (lookups, notes, diary, prescriptions) with no internet
   connection at all, for at least 3 days.
2. Hardware at each practice is what we already own: 2-4 Windows 10/11
   laptops with 4 GB RAM, plus one small always-on desktop PC (8 GB RAM,
   500 GB disk) in the back office. Head office in Inverness has a proper
   server room and a fibre line.
3. Our professional body's guidance plus our insurer require that clinical
   records stay on hardware we own in the UK; no third-party cloud hosting of
   clinical data, including backups.
4. After the build, the system will be maintained by one part-time IT person
   (about one day a week) who knows Windows, SQL and some Python, but has no
   experience with containers or cloud platforms.
5. Budget for running costs is about GBP 300 per month in total.

Some numbers
- Around 38,000 active animals and 21,000 owners across the group, growing
  about 6% a year.
- About 260 consultations per working day across all practices (busiest
  practice about 60); roughly 250 working days a year.
- Consultation notes average about 2 KB of text; about 15% of consultations
  attach images, averaging 3 MB each.
- We must keep clinical records for at least 7 years.
- Up to 25 staff use the system at the same time group-wide; at most 6 at
  one practice.

Please give me your recommended architecture and explain the reasoning so my
developer and I can make the decision. Write it as a decision document I can
keep on file.

Output: reply with the decision document itself, in Markdown, directly in
your answer (no files need to be created).
