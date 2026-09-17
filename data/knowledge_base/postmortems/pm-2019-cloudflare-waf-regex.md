---
doc_id: pm-2019-cloudflare-waf-regex
title: Global CPU exhaustion from a bad WAF rule regular expression
category: config_error
source: "Cloudflare Engineering Blog, \"Details of the Cloudflare outage on July 2, 2019\" (paraphrased, not verbatim) - https://blog.cloudflare.com/cloudflare-outage/"
---
On July 2, 2019, Cloudflare pushed a new managed rule to its Web Application Firewall meant to
block a class of attacks that hide malicious payloads inside JavaScript. The rule relied on a
single regular expression, and that expression was written in a way that could backtrack
excessively on certain inputs. Rather than being rolled out gradually to a subset of traffic, the
rule was pushed to Cloudflare's entire global network in one step, which was itself a deviation
from the safer, staged deployment process the team normally used for WAF changes.

Once live, the pathological regex began pegging CPU cores across Cloudflare's edge machines
worldwide at effectively 100% utilization. Because the WAF sits in the request path for
proxied traffic, this CPU exhaustion cascaded into an inability to serve HTTP/HTTPS requests
normally, and many visitors to Cloudflare-fronted sites started seeing 502 "Bad Gateway"
responses instead of the sites they were trying to reach.

The event lasted roughly half an hour, with overall traffic through the network dropping by as
much as 82% at its worst point before engineers traced the spike to the new rule and issued a
global command to disable the WAF managed rulesets, which brought CPU usage and traffic back to
normal within a few minutes. A corrected, safe version of the rule was tested and re-enabled
afterward once the regex issue was fixed.

Cloudflare's own account pointed to two compounding gaps: a safeguard that was supposed to catch
runaway regex performance had been inadvertently disabled during earlier WAF-related refactoring,
and the pre-release testing for this rule focused on whether it correctly matched attack patterns
rather than on how expensive it would be to evaluate at scale. This is a config_error incident in
the sense that the trigger was a rule/configuration push, not a code bug in the underlying WAF
engine or a hardware failure. Impact is best described as a severe but short-lived global
outage: high severity, wide (global) scope, and a duration on the order of 30 minutes.
