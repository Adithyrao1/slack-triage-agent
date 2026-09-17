---
doc_id: pm-2021-circleci-schema-migration
title: CircleCI jobs stuck "not running" after an incompatible database schema change
category: database
source: "CircleCI, \"Incident Report: November 8, 2021 - Jobs stuck in a 'not running' state,\" https://discuss.circleci.com/t/incident-report-november-8-2021-jobs-stuck-in-a-not-running-state/41890"
---
On November 8, 2021, CircleCI deployed a change to the PostgreSQL database behind its
job-distribution service that altered the data type of a field. The change was not backward
compatible: work queued after the deploy was written using the new type, while work that had
already been queued before the deploy still used the old type, so both formats existed side by
side in the same table.

The distribution service enforced strict schema validation on that field, so as soon as
old-format and new-format rows coexisted, validation began rejecting the rows it couldn't parse.
Jobs across both the Docker and machine executor fleets got stuck in a "not running" state.
Rolling the deploy back immediately made the situation worse rather than better, because it left
behind data already written in the new format that the older code also couldn't read.

The core disruption lasted from about 18:50 to 19:43 UTC -- under an hour -- but elevated queue
times and slower job starts continued for customers until roughly 20:19 UTC. CircleCI's own
writeup does not give a precise count of affected jobs or customers, describing the impact only
as broad across executor types, so exact scale beyond "widespread, sub-two-hour disruption"
isn't something the source states.

Engineers built and manually deployed a patched version of the distributor that tolerated the
problematic field instead of hard-failing on it, allowing queued work to drain. They also scaled
up compute capacity to work through the backlog, though provisioning new nodes and hitting cloud
provider rate limits slowed recovery specifically for machine executors. CircleCI followed up by
committing to stronger backward-compatibility testing for schema changes and more graceful
handling of unexpected field values in the distribution service.
