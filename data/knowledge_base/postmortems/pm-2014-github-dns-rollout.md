---
doc_id: pm-2014-github-dns-rollout
title: Partial DNS config rollout leaves caching and authoritative servers out of sync
category: config_error
source: "The GitHub Blog, \"DNS Outage Post Mortem\" (paraphrased, not verbatim) - https://github.blog/news-insights/dns-outage-post-mortem/"
---
In January 2014, GitHub's infrastructure team was rolling out firewall and router changes meant to
restrict which DNS servers were allowed to answer queries for github.com, as a defense against a
type of DNS-based amplification attack. The rollout was managed through their configuration
management tooling (Puppet), and it was supposed to update both an authoritative name server and
a separate caching name server together.

Because of a bug in the Puppet manifest driving the change, only the authoritative name server
actually picked up and restarted with the new configuration; the caching name server kept running
against its old configuration. That mismatch meant the caching server was still trying to reach
the authoritative server at an address that, under the new rules, was no longer allowed to answer
DNS queries, so lookups through the caching path began timing out instead of resolving.

The DNS failures were not the whole story: a downstream deployment process that happened to run
around the same time queried an internal service-discovery/provisioning API to generate zone
data, and because that API call itself depended on working DNS, it failed silently and the
deployment did not adequately validate the (bad) results before writing them into production zone
files -- compounding the outage. On top of that, some fileservers experienced memory pressure and
runaway process spawning during the incident, which added backpressure in the routing layer and
slowed recovery even after the DNS configuration itself was fixed. GitHub reports roughly 42
minutes of full unavailability plus an additional period (order of an hour and a half) of degraded
service for a subset of repositories, with full recovery achieved by the afternoon after manual
DNS zone fixes, removing misbehaving fileservers from rotation, and forcing a failover of stuck
processes.

The proximate root cause is a config_error: an incomplete/inconsistent configuration rollout
(one server updated, one not) caused by a flaw in the automation driving that rollout, which then
cascaded into a second, related configuration problem (bad zone data written without validation).
Because this incident predates more recent, more precisely time-stamped postmortems, GitHub's
write-up is the most authoritative source for exact figures; where it does not give a more precise
number (e.g., exact count of affected repositories), this summary does not invent one.
