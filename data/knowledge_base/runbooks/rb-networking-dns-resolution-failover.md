---
doc_id: rb-networking-dns-resolution-failover
title: DNS resolution failure / failover diagnosis runbook
category: networking
source: "adapted and paraphrased from Scoutflo-SRE-Playbooks, \"Route 53 DNS Resolution Failing\" (https://github.com/Scoutflo/Scoutflo-SRE-Playbooks/blob/master/AWS%20Playbooks/04-Networking/DNS-Resolution-Failing-Route-53.md); generalized here beyond the original's AWS/Route 53-specific tooling"
---
1. Confirm scope and symptom first: is this total resolution failure (NXDOMAIN/SERVFAIL for the affected domain everywhere), partial (only some resolvers/regions affected), or a resolution-succeeds-but-routes-to-the-wrong-place problem (e.g., a failover or weighted routing policy returning stale/unhealthy endpoints)? These point to different causes and should not be treated the same.

2. Check whether the authoritative zone itself is intact: confirm the hosted zone/domain still exists, has not expired or been suspended, and that its core records (A/AAAA/CNAME/ALIAS) are present and point at resources that are actually up. A missing or corrupted record at the authoritative level will fail for every resolver regardless of caching.

3. Verify delegation: confirm the domain's registered name servers match the name servers the authoritative DNS provider expects. Mismatched delegation (queries going to the wrong authoritative servers) is one of the most common causes of "it resolves for me but not for anyone else" issues, especially after a recent domain or provider migration.

4. Check TTLs and propagation timing before assuming a fix has fully rolled out. A long-lived TTL on a now-corrected record means some resolvers around the internet will keep serving the old (bad) answer until their cache expires; don't declare the incident resolved purely from a passing local lookup.

5. If using failover, weighted, or latency-based routing policies, check the health-check status behind each record. If every endpoint behind a failover/weighted policy is marked unhealthy simultaneously, the DNS layer may legitimately have nothing valid to return -- the real problem may be upstream (the endpoints themselves, or the health checker's own connectivity), not DNS configuration per se.

6. If records point to an alias/target resource (a load balancer, CDN distribution, or storage endpoint) rather than a literal IP, verify that target resource is itself healthy and reachable. Alias resolution failures are often misdiagnosed as "DNS is broken" when the actual fault is downstream of DNS.

7. Pull query logs (or equivalent resolver/edge logs) for the affected window and look at the actual response codes being returned (NXDOMAIN vs. SERVFAIL vs. stale/wrong answers) rather than relying only on synthetic checks -- the failure mode narrows down the likely layer significantly.

8. If nothing so far explains it, broaden the investigation: check DNSSEC validation state if enabled (a signature or key rollover issue can cause validating resolvers specifically to fail), test resolution from multiple independent networks/geographies (a single ISP's resolver cache poisoning or an upstream BGP issue can look identical to "DNS is down" from one vantage point), and confirm registrar-level status (locked/expired domains fail closed).

9. Once resolved, re-check from multiple external vantage points before declaring the incident closed, and if a routing-policy misconfiguration or an expired/mismatched delegation was the root cause, add monitoring/alerting for that specific class of drift so it is caught automatically next time rather than by user reports.
