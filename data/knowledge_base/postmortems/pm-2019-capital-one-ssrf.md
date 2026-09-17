---
doc_id: pm-2019-capital-one-ssrf
title: Capital One cloud data breach via SSRF against a misconfigured web application firewall
category: security
source: "Public reporting and case analyses of the Capital One 2019 breach, including coverage summarized by the MIT Center for Advanced Manufacturing Systems case study (cams.mit.edu) and industry write-ups (e.g. Appsecco's \"An SSRF, privileged AWS keys and the Capital One breach\"), paraphrased, not verbatim"
---
In March 2019, an attacker gained unauthorized access to a large volume of Capital One customer
data that was stored in cloud storage on AWS. The attacker reached that data by exploiting a
server-side request forgery (SSRF) weakness in a public-facing web application. In simplified
terms, SSRF lets an attacker trick a server into making requests on its own behalf to internal
endpoints it should not expose — in this case, the affected component was tricked into querying
AWS's instance metadata service and handing back temporary cloud credentials.

The real severity of the incident came from what those credentials could do once obtained: the
role attached to the affected component had far broader storage permissions than it needed for
its actual job, reportedly touching hundreds of storage buckets. That combination — an SSRF
foothold plus an overly permissive identity/access role — is what let the attacker enumerate and
copy a very large amount of customer data rather than a narrowly scoped subset. Root cause is
therefore best described as two compounding failures: a misconfigured web application firewall
that allowed the SSRF request through, and identity/access permissions that were not scoped to
least privilege.

The breach affected personal information for roughly 100 million people in the US and about 6
million in Canada, including names, addresses, credit scores and limits, and, for a smaller
subset, Social Security numbers and linked bank account numbers. The unauthorized access occurred
over a short window in March 2019 but reportedly went undetected for about four months, until an
outside tip led to its discovery in July 2019, after which Capital One publicly disclosed it days
later. Remediation included fixing the firewall misconfiguration, tightening the cloud IAM
permissions involved, and — over the following months — broader reviews of cloud configuration
and monitoring practices; the individual responsible was identified and criminally charged, and
Capital One later faced regulatory fines tied to the incident.

Category: security (SSRF combined with excessive cloud IAM permissions). Impact: one of the
largest publicly reported breaches of a major US bank's customer data, rated critical severity —
large-scale exposure of personal and some financial information, undetected for months.
