---
doc_id: pm-2022-google-london-cooling-failure
title: Cooling system failure during a UK heatwave takes down a Google Cloud zone
category: hardware_infra
source: "Google Cloud's public incident report (https://status.cloud.google.com/incidents/XVq5om2XEDSqLtJZUvcH) and Data Center Dynamics coverage (https://www.datacenterdynamics.com/en/news/googles-london-data-center-outage-during-heatwave-caused-by-simultaneous-failure-of-multiple-redundant-cooling-systems/)"
---
On July 19, 2022 -- the hottest day on record in London at the time -- a Google Cloud datacenter
building that hosts the europe-west2-a zone suffered a simultaneous failure of multiple, redundant
cooling systems. The building couldn't maintain a safe operating temperature under the combined
load of the extreme outside heat and the cooling failure, and to avoid permanent hardware damage
Google's engineers made the call to power down a portion of the affected zone a few hours after the
cooling problem began. While diagnosing and routing around the problem, an internal operational
error caused Google to redirect internal traffic away from all three zones in the europe-west2
region instead of just the one impaired zone, which widened the blast radius of the incident beyond
what the underlying hardware failure alone would have caused.

Customer-visible effects in europe-west2-a included abnormal terminations of a small set of
customer VMs, some regional persistent disk volumes dropping to single-redundancy mode (with a
subset of HDD-backed volumes seeing I/O errors), impaired zonal autoscaling, and some failed
regional persistent-disk creation requests. The other two zones in the region, europe-west2-b and
-c, continued serving VM operations normally throughout.

Google's engineers repaired the cooling system and had it back in service around midday on July 19,
but restoring full service -- bringing powered-down capacity back up safely and clearing the
backlog of affected disks and VMs -- took much longer: Google's own incident report puts the
incident's start at roughly 06:33 Pacific on July 19 and its full close at 21:20 Pacific on July 20,
a window of about 39 hours from first detection to complete resolution, even though the cooling
hardware itself was fixed much sooner.

Root cause is physical/hardware infrastructure (redundant cooling systems failing together during
extreme heat), compounded by an operational/process error in how the response was scoped. Given a
single-zone, partial-impact outage (VM terminations for "a small set" of instances, other zones
unaffected) but a multi-day total resolution window, this is reasonably rated as high, rather than
critical, severity -- serious enough to be user-visible and long-running, but bounded to one zone
rather than a full regional or multi-region outage.
