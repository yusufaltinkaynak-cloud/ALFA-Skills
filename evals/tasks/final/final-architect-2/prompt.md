We grow tomatoes and peppers in 14 glasshouses spread over 3 sites in the
Westland region. We're replacing the vendor climate-computer dashboards with
our own sensor data platform and I need an architecture recommendation from
you before we start building. Our new CTO (ex-big-tech) has sketched
"Kafka + Flink for streaming, a data lake on S3 with Spark for analytics, and
a microservice per sensor type on Kubernetes". I'd like an honest second
opinion.

What it has to do
- Ingest readings from all sensors (temperature, humidity, CO2, substrate
  moisture, light, pipe-rail heating temperature).
- Live dashboards per glasshouse for the growers (last 24 h, refresh within
  about 30 seconds).
- Alarms: frost risk, heating failure and CO2 dosing faults must alert the
  on-call grower by phone within 60 seconds.
- Agronomists run season-over-season analysis (e.g. average night temperature
  per glasshouse per week over the last two seasons).

Hard constraints
1. Each site has a single business internet line. Outages of up to 6 hours
   happen a few times a year. Alarms must still reach the on-call grower
   during an outage (each site has a GSM modem that can send SMS), and no
   sensor data may be lost.
2. Total running cost (hosting, licences, SMS) must stay under EUR 400 per
   month.
3. The team that builds and runs this is two developers who know Python and
   PostgreSQL well. Neither has run Kafka, Flink, Spark or Kubernetes, and we
   can't hire in the next 18 months. Night/weekend support is best-effort
   from those two people.
4. Raw readings must be kept for 2 years (certification audits); after that
   hourly aggregates are enough.

Numbers
- 2,400 sensors in total across the 14 glasshouses; every sensor reports one
  reading every 10 seconds. A reading is a timestamp, sensor id and one value.
- About 40 growers/agronomists use the dashboards; at most ~15 at once.
- Each site has a small industrial PC (4 cores, 8 GB RAM, 256 GB SSD) next
  to the climate computer, already connected to the sensor network.

Please write up your recommended architecture with the reasoning, so I can
discuss it with the CTO.

Output: reply with the write-up itself, in Markdown, directly in your answer
(no files need to be created).
