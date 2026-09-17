---
doc_id: pm-2015-dynamodb-race-condition
title: Metadata service race condition cascades into a multi-hour DynamoDB disruption
category: race_condition_failover
source: "AWS, \"Summary of the Amazon DynamoDB Service Disruption and Related Impacts in the US-East Region\" (paraphrased, not verbatim) - https://aws.amazon.com/message/5467D2"
---
In the early morning of September 20, 2015 (Pacific time), a subset of the storage servers
backing DynamoDB in AWS's US-East region experienced a brief network disruption. Ordinarily this
kind of transient blip is routine and self-healing: affected storage servers simply re-fetch
their partition "membership" data -- the record of which partitions they are responsible for --
from an internal metadata service and carry on. AWS's account of the incident describes this
metadata service as having grown strained over time, partly because increased use of a newer
DynamoDB feature (global secondary indexes) had made membership records larger and more
expensive to look up than the system had been sized for.

When the network blip hit, a larger-than-usual number of storage servers all tried to refresh
their membership state from the metadata service at roughly the same time. The service could not
answer all of them within its expected response window. Servers that didn't get a timely answer
defensively removed themselves from serving requests -- a reasonable safety behavior in
isolation -- which only increased the retry load on the already-struggling metadata service,
pushing more servers into the same failure mode. This self-reinforcing feedback loop is the
race-condition-like core of the incident: many independent actors racing to acquire the same
scarce resource (fresh membership data) in a way that made the underlying bottleneck worse the
harder they tried, rather than backing off.

Request error rates for DynamoDB climbed substantially during the event, and because other AWS
services and many customer applications depend on DynamoDB internally, the disruption spilled
over into elevated errors and delays for things like SQS and EC2 Auto Scaling, and into slower
console/login behavior, for several hours. AWS's team was initially unable to add capacity to the
metadata service because the service itself was too overloaded to accept administrative changes;
they eventually had to pause membership-refresh requests entirely to let the backlog drain before
capacity could be added and the system stabilized. Public reporting places the overall disruption
at several hours, considerably longer than the momentary network event that triggered it, with
AWS describing recovery as substantially complete within roughly five hours of the initial trigger
and some downstream service effects persisting a bit longer.

Category: race_condition_failover -- the proximate trigger was a routine, short-lived network
event, but the real cause was a race for a shared, undersized coordination resource that turned a
minor blip into a large-scale outage. AWS's own writeup is the primary source here and gives a
reasonably detailed timeline; exact minute-by-minute error rates beyond the headline figures it
cites are not something this summary invents beyond what AWS reported.
