We grow tomatoes and peppers in 14 glasshouses on 3 sites and want our own
sensor data platform instead of the vendor dashboards. Our new CTO suggests
Kafka + Flink, an S3 data lake with Spark, and a microservice per sensor type on
Kubernetes. Second opinion?

Facts: 2,400 sensors, one reading every 10 s each; live dashboards for ~40
growers (15 at once, 30 s refresh); frost, heating-failure and CO2 alarms must
reach the on-call grower's phone within 60 s, even during internet outages of up
to 6 h (each site has a GSM modem and a small 4-core/8 GB/256 GB PC); no data may
be lost; keep raw readings 2 years, then hourly aggregates; EUR 400/month budget;
two developers who know Python and PostgreSQL, no hires for 18 months.

What architecture should we go with?
