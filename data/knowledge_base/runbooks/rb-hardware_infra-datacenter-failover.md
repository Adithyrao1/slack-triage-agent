---
doc_id: rb-hardware_infra-datacenter-failover
title: Datacenter/hardware failure -- failover to a healthy zone or region
category: hardware_infra
source: "adapted/paraphrased from AWS Well-Architected Framework, Reliability Pillar, REL11-BP02 \"Fail over to healthy resources\" (https://docs.aws.amazon.com/wellarchitected/latest/framework/rel_withstand_component_failures_failover2good.html), combined with general practice observed across public power/cooling/fire postmortems (OVHcloud, AWS, Google Cloud)"
---
1. Confirm this is a physical/hardware-infrastructure event, not a software or config issue: check
   facility power/cooling status, hardware health dashboards, and provider status pages for a
   specific building, rack, availability zone, or region. Do not assume a generator, UPS, or
   cooling system that "started" or "reported healthy" is actually carrying load -- verify with a
   real telemetry signal (voltage/temperature/current), not just a status flag.
2. Establish blast radius immediately: which specific facility/AZ/region is impaired, and which
   services, replicas, or customers depend on capacity physically located there. Distinguish a
   single-resource failure (one host, one rack) from a location-level impairment (one building,
   one AZ, one region) -- the response differs sharply in scope.
3. If life-safety systems are involved (fire, smoke, water), physical safety and facilities/fire
   response take priority over service restoration; do not attempt remote power-cycling or
   re-energizing equipment until facilities/on-site staff confirm it's safe to do so.
4. If a failover design exists for the affected component (multi-AZ database, load-balanced
   compute across zones, DNS/traffic-manager routing across regions), trigger it deliberately
   rather than waiting for automatic detection to be certain -- confirm the target
   zone/region actually has spare capacity and is healthy before shifting load onto it, to avoid
   a cascading overload of the failover target.
5. Watch for control-plane or management-plane degradation as a secondary effect: a single
   facility's power event can take down control-plane services that customers outside the
   affected zone depend on (provisioning, load-balancer reconfiguration, failover APIs
   themselves). Confirm whether the tools you need to execute failover are themselves still
   healthy before relying on them.
6. Communicate scope and status honestly and early, including uncertainty: state what's confirmed
   down, what's degraded, what's unaffected, and update as facts change -- do not promise a
   resolution time before facilities/hardware teams confirm root cause is contained.
7. Once the physical issue (power, cooling, hardware) is confirmed resolved, restore capacity
   gradually rather than all at once: bring hardware back online in stages, verify each stage's
   health (temperature, disk integrity, replication lag) before adding load, and hold a dampening
   period before failing traffic back to the recovered location to avoid flapping.
8. Treat any data written during the degraded window as suspect until verified: check for silent
   data loss, corruption, or single-redundancy exposure (e.g., a replica pair reduced to one
   healthy copy) before declaring full recovery, and communicate to affected customers if any data
   loss is confirmed rather than only reporting on availability.
9. Post-incident: verify that backup power/cooling systems that "should" have failed over
   correctly are tested under realistic load conditions (not just a clean start-up test), and that
   the failover/runbook automation used during the event is updated based on what actually worked
   or didn't.
