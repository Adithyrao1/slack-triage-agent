---
doc_id: pm-2018-basecamp-integer-overflow
title: Basecamp forced into read-only mode after a database integer column ran out of room
category: database
source: "Signal v. Noise (Basecamp/37signals engineering blog), \"Postmortem on the read-only outage of Basecamp on November 9th, 2018\" by DHH, https://m.signalvnoise.com/postmortem-on-the-read-only-outage-of-basecamp-on-november-9th-2018-9165c315ee7f"
---
On November 9, 2018, Basecamp 3 was forced into a read-only state for close to five hours.
Existing projects, messages, to-do lists, and files remained viewable, but nothing new could be
created or edited anywhere in the product during that window.

The root cause was a single, extremely high-traffic internal table -- an "events" table used to
log nearly every user action, from posting a message to checking off a to-do -- whose primary
key column had been defined as a standard 32-bit integer rather than a 64-bit big integer. That
column hit its hard ceiling of a little over 2.1 billion, and the database refused to accept any
further inserts into it. Because so much unrelated product functionality routed through writes
to that same table, the failure cascaded into blocking writes across the whole application
rather than staying contained to one feature. Basecamp's own account notes the team was already
in the middle of migrating that column to a larger type when the ceiling was hit -- they knew
about the risk but didn't finish the fix in time.

All write operations across Basecamp 3 were unavailable for roughly five hours (reported as
starting in the morning and resolving around midday, Central time); reads continued to work
normally throughout, so the incident is best described as a full write outage / partial
(read-only) availability event rather than a total outage.

Resolution came from completing the in-progress migration of the events table's primary key to a
64-bit big integer, which reopened room for new rows and let writes resume. Basecamp's writeup
was notably candid that this was an already well-known class of problem in the Rails/database
community -- Rails had switched its own default column type to big integers years earlier -- and
that they had already identified and begun remediating it, just not quite fast enough to beat
the actual runout.
