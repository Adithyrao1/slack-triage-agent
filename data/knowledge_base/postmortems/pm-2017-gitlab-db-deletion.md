---
doc_id: pm-gitlab-2017-db-deletion
title: Engineer accidentally deletes production database directory during a live incident
category: database
source: "GitLab's public 2017-01-31 postmortem (paraphrased, not verbatim)"
---
While responding to replication lag caused by spam-related load on the primary database, an
on-call engineer tried to clear a stalled secondary replica's data directory to force a resync.
Working on the wrong terminal tab, they ran the removal command against the primary database
instead. Within seconds most of the primary's data directory was gone, and the deletion could
not be interrupted in time to save more than a small fraction of it.

None of the existing backup mechanisms turned out to be reliable at that moment: scheduled disk
snapshots were infrequent, one logical backup approach had been silently failing for months
without alerting anyone, and other replicas were too far behind to serve as a clean source.
Engineers ultimately restored service from a snapshot that was several hours old, so a real
window of writes -- issues, comments, and account data -- was permanently lost. The service was
degraded or unavailable for close to six hours while the restore happened, live-streamed
publicly as the team worked the incident.

Root cause was procedural as much as technical: a manual, high-risk command run against
production during a stressful incident with no safety check, compounded by backup coverage that
looked adequate on paper but had quietly stopped working. Category: database (data loss from an
unsafe operational action plus an undetected backup failure). Impact: multi-hour full outage
with permanent partial data loss -- rated critical severity.
