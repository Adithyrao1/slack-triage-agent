---
doc_id: pm-2015-google-lightning-persistent-disk
title: Repeated lightning strikes cause permanent data loss on a Google Compute Engine zone
category: hardware_infra
source: "Google Compute Engine's public incident report #15056 (https://status.cloud.google.com/incident/compute/15056)"
---
On August 13, 2015, a European Google datacenter powering the europe-west1-b Compute Engine zone
was hit by four successive lightning strikes on the local utility grid within a short window.
Each strike caused a brief loss of grid power to the storage systems backing persistent disks in
that zone. Battery-backed systems were designed to ride out a single short outage, but the
repeated, closely-spaced strikes meant some storage hardware drained its batteries further than a
normal single-outage scenario, leaving a subset of in-flight or recently written data more exposed
than usual.

The immediate operational impact was that about 5% of Standard Persistent Disks in the
europe-west1-b zone experienced at least one I/O read or write failure during the incident window,
and management operations like taking new snapshots also failed against affected disks while the
issue was ongoing. SSD-backed persistent disks, existing snapshots, and local SSDs were not
affected. Google restored the large majority of affected disks over the following days, but
reported that a very small remainder -- described as under 0.000001% of the total persistent disk
capacity in that zone -- was left permanently unrecoverable, meaning a small number of customers
lost data outright rather than experiencing only temporary unavailability.

Google's stated root cause was squarely physical: repeated utility-grid lightning strikes
overwhelming the battery-backup margin that storage hardware in that facility had been designed
around, rather than any software or configuration error. As a mitigation, Google said it would
upgrade storage hardware to be more resilient to this kind of repeated power interruption, and it
used the incident to reinforce guidance that customers relying on a single zone remain exposed to
datacenter-level physical events and should keep independent backups or cross-zone/cross-region
replicas of anything they can't afford to lose.

Categorization: this is a hardware/physical-infrastructure incident (utility power disruption from
a natural event affecting storage hardware), with a real but very small permanent-data-loss
footprint and a multi-day window (initial impact August 13, incident closed August 16, per
Google's own incident report) before Google considered the matter fully resolved. Given the
data-loss component, even though it affected a tiny fraction of overall capacity, this is
reasonably rated as a high-severity incident for the specific customers affected, rather than a
brief transient blip.
