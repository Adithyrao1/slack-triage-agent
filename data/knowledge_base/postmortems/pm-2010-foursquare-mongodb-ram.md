---
doc_id: pm-2010-foursquare-mongodb-ram
title: Foursquare check-in outage from a MongoDB shard running out of memory
category: database
source: "Foursquare/10gen public post-mortem discussion, October 2010 (https://groups.google.com/g/mongodb-user/c/UoqU8ofp134); also covered by InfoQ (https://www.infoq.com/news/2010/10/4square_mongodb_outage/)"
---
In October 2010, Foursquare's check-in feature became unavailable for an extended period. At
the time, all check-in data lived in MongoDB split across two shards, with the working set of
each shard expected to fit entirely in a machine's RAM (roughly 66GB per box). Check-in activity
wasn't evenly distributed by the sharding key, so one shard grew hotter than the other and
eventually outgrew the physical memory available to it.

Once that shard's data no longer fit in RAM, MongoDB had to fall back on disk reads and writes
far more often, and performance collapsed. An earlier attempt to relieve the pressure by moving
a slice of data onto a new third shard didn't free up as much memory as hoped, because the
records were small and fragmented -- removing a given share of records didn't free a
proportional share of memory pages. The team also lacked fine-grained capacity monitoring, so
the imbalance wasn't visible until it had already caused an outage.

Public accounts describe the check-in feature as down or badly degraded for roughly half a day
to just under a day (estimates in the 11-17 hour range across the incident), with engineers from
10gen (MongoDB's maker at the time) assisting directly. No precise request- or user-level impact
numbers were published beyond "check-ins were effectively unavailable" during that window, so
exact severity beyond "prolonged full-feature outage" should be treated as approximate.

Resolution involved an offline repair/compaction pass on the affected shard to reclaim memory,
adding further shards, and rebalancing data using a sharding key that better matched real usage
patterns. Following the incident, MongoDB's maintainers said they would work on automatic
chunk-splitting/balancing and on making compaction possible online rather than requiring
downtime, so a similar imbalance wouldn't force a repeat of this kind of outage.
