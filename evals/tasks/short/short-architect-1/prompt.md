I run 9 rural vet practices in the Scottish Highlands and islands, on paper cards
and an old Access database per practice. I want one proper patient-records
system and need an architecture to hand to our developer. Two agencies pitched
cloud microservices on Kubernetes and a hosted multi-tenant product; I'm not sure.

Facts: practices often lose internet for a day or more after storms and must
keep working for 3 days offline; each practice has 2-4 4 GB laptops and one
8 GB always-on desktop, head office in Inverness has a server room and fibre;
clinical records must stay on hardware we own in the UK, backups included; one
part-time IT person (Windows, SQL, some Python) will maintain it; GBP 300/month
running costs. ~38,000 animals, 21,000 owners, 260 consultations a day, 15% with
~3 MB images, 7-year retention, up to 25 concurrent users. Vets must be able to
look up animals seen at other practices.

What should we build?
