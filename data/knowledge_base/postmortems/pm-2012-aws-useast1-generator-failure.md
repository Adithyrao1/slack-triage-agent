---
doc_id: pm-2012-aws-useast1-generator-failure
title: Generator failure during an electrical storm takes down an AWS availability zone
category: hardware_infra
source: "AWS's own public summary of the June 29, 2012 service event (https://aws.amazon.com/message/67457/)"
---
On the evening of June 29, 2012, a severe electrical storm swept through Northern Virginia and
produced a large voltage spike that hit the electrical switching equipment feeding two datacenters
that together backed a single Availability Zone in the US-EAST-1 region. One of the two
datacenters transferred to generator power cleanly. In the other, the backup generators started
but each one independently failed to reach a stable voltage as it was brought online, so utility
power loss was not covered by the generators as designed. Servers in that facility kept running
on uninterruptible power supply (UPS) battery power instead, and once a second utility failure hit
roughly half an hour later, the UPS units drained and a portion of the servers in that facility
lost power outright.

Roughly 7% of EC2 instances in the affected Availability Zone went offline, along with a
comparable share of EBS volumes; some RDS instances (including Multi-AZ deployments that were
supposed to fail over automatically) were also disrupted. AWS has said a software bug in their
Multi-AZ RDS failover logic, introduced in an earlier release, delayed some of those automatic
failovers. Separately, a latent bug in the Elastic Load Balancing (ELB) control plane made it
harder for customers to manually shift traffic away from the bad zone, and EC2/EBS control-plane
services were degraded region-wide for a window of roughly an hour, which blocked even customers
outside the affected zone from launching new instances or volumes during that time.

Full utility power was restored to the affected facility within about an hour of the initial spike,
and AWS reports control-plane functionality was restored roughly two hours after the incident
began, with the large majority of affected EC2 instances and EBS volumes recovered within a few
hours after that (AWS cites 90% of EBS volumes recovered by around 2:45am PDT, several hours after
the initial failure around 7:24pm PDT).

Root cause here is squarely hardware/physical infrastructure: backup generators failing to
stabilize and pick up load during a real utility outage, compounded by software bugs in failover
and control-plane systems that turned a single-facility power problem into a broader
availability-zone and partial region-level disruption. Given the impact was confined to one
Availability Zone (roughly 7% of instances) with most of the disruption resolved within several
hours, this reads as a high-severity, single-AZ incident rather than a region-wide catastrophe,
though the control-plane degradation briefly affected customers outside the AZ as well.
