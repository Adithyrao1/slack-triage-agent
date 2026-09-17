---
doc_id: pm-2020-cloudflare-backbone-router
title: Backbone router config change misroutes global traffic through Atlanta
category: config_error
source: "Cloudflare Engineering Blog, \"Cloudflare outage on July 17, 2020\" (paraphrased, not verbatim) - https://blog.cloudflare.com/cloudflare-outage-on-july-17-2020/"
---
On July 17, 2020, Cloudflare's network engineers were dealing with congestion on a backbone
link between Newark and Chicago that was unrelated to any customer-facing problem. As part of
addressing that congestion, they made a change to a router in Atlanta intended to remove a
routing policy term that was no longer needed. Instead of disabling that specific policy term
cleanly, the change left behind a broader condition, and the practical effect was that the
Atlanta router began advertising all of Cloudflare's backbone routes to every other backbone
router with an artificially high preference value.

Because that advertised preference was higher than the normal preference used for routes to
Cloudflare's own local server infrastructure, other routers across the backbone started sending
traffic toward Atlanta that had no business going there. Atlanta was quickly overwhelmed with
traffic it was never meant to carry, and the resulting congestion and route flapping produced a
sharp, global drop in reachability for many sites and services that sit behind Cloudflare.

The core disruption lasted about 27 minutes, with total network traffic dropping by roughly half
at its worst point, and a further stretch of secondary logging/monitoring congestion continued for
some time after the main routing problem was fixed. Data centers across North America, South
America, and Europe were all affected to varying degrees, and a number of well-known sites and
services that route through Cloudflare experienced visible slowdowns or errors during the window.
Engineers resolved the acute issue by isolating and disabling the Atlanta router, which let the
network fall back to normal routing, and Cloudflare later put global limits on how many routes a
single backbone router can advertise plus tightened how local-preference values are set, so a
similar single-router misconfiguration could not again pull in traffic for the entire network.

This incident is squarely a configuration-error case: a router policy edit that was intended to be
narrow and low-risk ended up changing route-preference behavior across the whole backbone,
illustrating how a small config change in one location can have global blast radius in a
tightly-coupled network. Duration and impact are well documented by Cloudflare (approximately 27
minutes at network-wide reduced capacity, roughly 50% traffic drop), making severity high but the
outage itself relatively short.
