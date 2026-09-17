---
doc_id: pm-2017-aws-s3-input-error
title: Mistyped capacity-removal command takes down S3 in us-east-1
category: config_error
source: "AWS \"Summary of the Amazon S3 Service Disruption in the Northern Virginia (US-EAST-1) Region\" (paraphrased, not verbatim) - https://aws.amazon.com/message/41926/"
---
On the morning of February 28, 2017, an S3 operator in AWS's US-EAST-1 region was working through
an established playbook to take a small number of servers out of one S3 subsystem so a slow
billing-related issue could be debugged. The command used to do this accepted a set of servers to
remove as input, and on this run one of those inputs was entered incorrectly, so instead of
pulling a handful of machines out of service, a much larger set of servers was removed than
intended.

The servers that were unexpectedly removed turned out to support two other subsystems beyond the
one the operator meant to touch: the index subsystem, which tracks the metadata and location of
every object stored in the region, and the placement subsystem, which allocates storage for new
objects and itself depends on the index subsystem. Removing enough capacity from both meant they
needed a full restart, and because neither subsystem had been restarted at that scale in years,
the restart itself took much longer than expected as every metadata partition had to be
revalidated before it could safely serve requests again.

While the index and placement subsystems were down, S3 requests failed broadly in the region --
not just GET/PUT/LIST/DELETE against S3 directly, but many dependent AWS services and
customer-facing products that store data or state in S3, including parts of EC2 instance launches
and other AWS consoles. Public reporting also noted knock-on effects on a number of well-known
external sites and apps that depend on S3 for storage. Recovery happened in stages: enough index
capacity came back for read-type requests around midday, full index recovery followed roughly
under an hour later, and the placement subsystem (and therefore full S3 write functionality) was
confirmed healthy a bit after that -- putting total disruption at a little over four hours from
the initial command to full recovery.

The root cause was explicitly an operational/configuration error: a tool that let a single
mistyped input remove far more production capacity than intended, with no built-in floor on how
much capacity could be pulled at once. AWS's follow-up work focused on slowing that tool down,
adding minimum-capacity guardrails, and auditing other operational tools for the same class of
gap, plus restructuring the affected subsystems to restart in smaller, faster-to-validate cells.
Severity was high given the multi-hour, multi-service, effectively global (from a customer
perspective) impact, even though the underlying resource involved was a single region.
