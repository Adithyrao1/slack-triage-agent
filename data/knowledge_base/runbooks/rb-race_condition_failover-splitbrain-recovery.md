---
doc_id: rb-race_condition_failover-splitbrain-recovery
title: Diagnosing and recovering from a split-brain after automatic failover
category: race_condition_failover
source: "synthetic (no public match found) - informed by publicly reported incident structure (e.g. GitHub's October 2018 postmortem, https://github.blog/news-insights/company-news/oct21-post-incident-analysis/) rather than adapted from a single existing runbook"
---
1. Confirm split-brain, don't assume it. Check whether more than one node/region currently
   believes it is primary/leader for the same dataset (query each cluster's own topology state,
   e.g. orchestration tool status, not just its self-reported role). Treat any partition or
   failover-manager alert from the last few minutes as a trigger to check this explicitly.
2. Immediately stop the bleeding before investigating further: pause or reject new writes at the
   application/proxy layer to any node whose primary status is in doubt. It is safer to briefly
   halt writes on both sides than to let two primaries keep diverging while you investigate.
3. Identify the exact window of divergence: find the last point both sides agree was consistent
   (last confirmed fully-replicated transaction/offset), and enumerate what each side accepted
   after that point that the other side does not have. Do this before attempting any failback.
4. Do not fail back to the "original" primary by default. Decide which side's writes to keep
   based on business rules (e.g. most complete, most recent, least customer-impacting to drop),
   not simply on which side was primary before the incident.
5. Reconcile explicitly: either replay/merge the divergent writes from the side being discarded
   into the side being kept (if the data model supports safe merge), or capture the discarded
   writes to a durable side location for manual/customer-facing follow-up if they cannot be
   merged automatically. Never silently drop divergent writes without capturing them somewhere.
6. Re-establish a single topology only after reconciliation: demote every node except the one
   agreed-upon primary, and hold background/downstream processing (webhooks, queues, derived
   caches, search indexes) until you're confident the primary's data is consistent, then let that
   backlog drain in a controlled way rather than all at once.
7. Re-enable writes gradually and watch replication lag, error rates, and any consistency checks
   before declaring the incident resolved.
8. Post-incident, treat the automatic failover system itself as part of the root cause to review:
   check whether it can be made to detect (or at least flag) potential split-brain conditions
   before or immediately after promoting a new primary, whether promotion should require a
   quorum/consensus check rather than a single node's view of the partition, and whether there is
   a safe automatic "fence the old primary" step so a demoted node truly stops accepting writes
   rather than merely being expected to.
