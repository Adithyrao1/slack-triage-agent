---
doc_id: pm-2019-salesforce-permissions-script
title: Salesforce outage after a faulty database script over-granted data permissions
category: database
source: "SiliconANGLE, \"Salesforce recovers from outage caused by faulty database script\" (2019-05-19), https://siliconangle.com/2019/05/19/salesforce-recovers-outage-caused-faulty-database-script/; also reported by The Register, https://www.theregister.com/2019/05/20/salesforce_outage_continues/"
---
On May 17, 2019, Salesforce ran a database script meant to make a routine, narrow update to
permission settings. Instead, the script applied far too broadly: it granted many users --
including standard, non-admin profiles in a set of affected organizations (public reporting
focused on orgs that also held Pardot marketing licenses) -- sweeping "modify all data"-style
access, giving them read and write access to information well beyond what their normal roles
allowed.

The root cause was an error in that database script during a scheduled update: it rewrote
permission/access-control data at a much broader scope than intended, effectively collapsing the
normal access boundaries for the organizations it touched. Because the mistake was in the
permission data itself rather than just a bug in application code, a simple code rollback would
not have restored the correct access boundaries on its own.

Salesforce judged that leaving affected orgs online with broken access controls was riskier than
taking them offline, so as a protective measure it blocked access to entire instances while
repairs were made -- which meant some customers who weren't directly affected by the bad
permissions still lost access as a side effect of that mitigation. The outage ran from the
afternoon of May 17 into the early morning of May 18, roughly a day in total (public reporting
describes it as on the order of 15-27 hours depending on the org/instance); exact customer or
organization counts were not officially disclosed, so the scale is best described qualitatively
as "a meaningful slice of Salesforce's customer base," not a precise figure.

Salesforce's engineers pulled the faulty script and worked through restoring the correct
permission settings before reopening access instance by instance, rather than restoring from a
database backup, since the underlying customer data itself was intact -- only the access rules
layered on top of it were wrong.
