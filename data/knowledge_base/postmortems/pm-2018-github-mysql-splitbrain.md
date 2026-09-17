---
doc_id: pm-2018-github-mysql-splitbrain
title: 43-second network blip triggers a MySQL split-brain via automated failover
category: race_condition_failover
source: "GitHub Engineering Blog, \"October 21 post-incident analysis\" (paraphrased, not verbatim) - https://github.blog/news-insights/company-news/oct21-post-incident-analysis/"
---
On the evening of October 21, 2018, routine maintenance on failing optical networking gear
briefly severed the link between GitHub's primary US East Coast data center and the rest of its
network. Connectivity came back after roughly 43 seconds, but that short a gap was enough to
set off a chain reaction: Orchestrator, the tool GitHub uses to manage MySQL topology and
automatic failover, interpreted the partition as the East Coast primary being unreachable and
promoted a MySQL cluster on the West Coast to take over write traffic.

The problem was timing. During those same 43 seconds, the East Coast database had already
accepted a batch of writes from application servers that had not yet replicated west. Once the
West Coast cluster was promoted and started accepting new writes of its own, GitHub effectively
had two primaries that had each taken writes the other didn't have -- a split-brain. Because the
inconsistency wasn't obvious immediately, the divergent, unreconciled writes kept accumulating for
some time before engineers fully understood what had happened, which meant the fix couldn't be a
simple failback -- any path back to a single consistent primary meant carefully reconciling or
discarding some set of writes without corrupting data.

GitHub's response combined halting further application writes, working out which rows on each
side were safe to keep, and restoring/replicating data back into a single consistent topology,
while queued side effects (webhook deliveries, Pages builds, and similar background work) were
held back and processed once consistency was restored. The publicly reported total incident
window was about 24 hours, considerably longer than the seconds-long trigger, and the impact was
limited to metadata such as issues, pull requests, and related site data -- GitHub stated that
Git repository/code data itself remained intact and available throughout.

The root cause is squarely a race-condition/failover story: an automated failover system did
exactly what it was designed to do (protect availability during a detected partition), but the
timing of that promotion relative to in-flight, not-yet-replicated writes produced a split-brain
that a purely automatic system had no way to resolve safely on its own. Category:
race_condition_failover. Impact: roughly a day of degraded consistency and processing backlog
following a partition that itself lasted under a minute -- high severity given the duration and
that it affected core collaboration data, though GitHub's own account is clear that no repository
code was lost.
