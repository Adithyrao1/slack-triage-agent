---
doc_id: pm-2021-ovhcloud-strasbourg-fire
title: Fire destroys an OVHcloud datacenter building in Strasbourg
category: hardware_infra
source: "OVHcloud corporate newsroom updates on the Strasbourg site (https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/) and the French BEA-RI investigation summary reported by The Register (https://www.theregister.com/2021/03/10/ovh_strasbourg_fire/)"
---
In the early hours of March 10, 2021, a fire broke out in an energy/electrical room at OVHcloud's
Strasbourg datacenter campus, which was made up of four interconnected buildings (SBG1-SBG4).
Detection systems triggered and firefighters responded quickly, but the fire still spread and
OVHcloud had to cut power to the entire campus to let firefighting operations proceed safely.
One building, SBG2, was destroyed outright, losing an estimated 14,000+ servers; the neighboring
SBG1 building was also seriously damaged, while SBG3 and SBG4 stayed structurally intact but were
taken offline for cleaning because of soot and smoke contamination. A later technical investigation
by France's BEA-RI industrial-risk agency looked at possible contributing factors (including a
reported water leak near an inverter) but did not reach a fully conclusive determination of the
exact ignition cause.

The customer-facing impact was large: OVHcloud reported roughly 120,000 customer services across
bare-metal, VPS, public cloud, and hosted-private-cloud offerings were fully or partially affected,
and independent reporting at the time estimated a similar scale of affected websites and domains
tied to the outage. Some customers who had only a single copy of their data or backups hosted in
SBG2 lost that data permanently, since it was the only building actually destroyed by the fire;
other customers on SBG1, SBG3, or SBG4 saw extended downtime while those facilities were inspected,
cleaned, and brought back online.

Recovery was measured in weeks, not hours: OVHcloud says it mobilized dozens of staff on-site
around the clock, ramped up server manufacturing at its own factory to replace destroyed hardware,
and had recovered the large majority (OVHcloud cited roughly 113,000 of the ~120,000 affected
services) by late April 2021 -- about six weeks after the fire. SBG2 itself was never rebuilt on
the same footprint; affected customers were migrated to replacement capacity elsewhere.

This is a hardware/physical-infrastructure incident (fire destroying compute/storage hardware and
power/energy infrastructure), not a software or configuration failure. Given that one entire
building was permanently destroyed with confirmed unrecoverable data for some customers, and
recovery for the broader customer base took on the order of weeks, this incident is best
categorized as critical severity with a multi-week resolution window, though we don't have a
single official "time to full resolution" figure beyond OVHcloud's own late-April recovery update.
