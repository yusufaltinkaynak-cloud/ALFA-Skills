# Outbox
Outbox.publish(id, payload) adds a pending message. Re-publishing an ID already
pending or successfully delivered is a no-op (first payload wins).
flush(send, limit=None) sends pending messages in insertion order, calls
send(id, payload), and returns the number delivered by that call. None means all;
0 sends nothing; a negative limit raises ValueError before sending anything.
A message is acknowledged only after send returns successfully. If send raises,
propagate it; keep the failed message and every subsequent message pending in
order. Earlier successes stay acknowledged. A later flush resumes at the failed
message. Reentrant or concurrent use is out of scope. Do not claim exactly-once
network effects: a remote receiver may need deduplication after an ambiguous error.
Keep the public class/method signatures.
