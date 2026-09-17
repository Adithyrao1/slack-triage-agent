---
doc_id: rb-config_error-bad-config-rollback
title: Detecting and rolling back a bad configuration push
category: config_error
source: "adapted from the public \"high-error-rate\" runbook in durrello/incident-response-runbooks (GitHub) - https://github.com/durrello/incident-response-runbooks - plus general SRE gradual-rollout/kill-switch practice, paraphrased and extended for config-specific incidents (not verbatim)"
---
1. Confirm the signal and blast radius before touching anything: is the alert (error-rate spike,
   latency spike, CPU spike, traffic drop) affecting one endpoint/service or many, one
   region/pop or the whole fleet? A sudden, broad, multi-service change in behavior is a strong
   hint that something shared -- a config, rule, or flag -- changed recently, rather than a
   single service bug.

2. Pull the timeline of everything that changed in the window right before symptoms started:
   deploys, config pushes, feature-flag flips, WAF/routing/rule updates, and infrastructure
   changes. Line up the first bad data point against each change's rollout time. A tight
   correlation between "config X went out" and "errors/CPU/latency started" is your primary
   suspect -- treat it as guilty until proven innocent rather than continuing to investigate
   deeper root cause while impact continues.

3. Prefer the fastest safe mitigation over full diagnosis. In rough order of speed: (a) flip the
   specific feature flag or rule off via its known kill-switch path if one exists -- this is
   usually seconds; (b) revert/undo the specific config or rule push (e.g. re-apply the last known
   good rule set, roll back the config repo commit) if a flag path doesn't exist; (c) roll back
   the full deployment/config bundle as a last resort if you can't isolate the specific change.
   Use whichever mechanism was actually built and tested in advance -- an ad-hoc hand edit under
   pressure is itself a common source of a second incident.

4. If the bad config was rolled out progressively (staged/canary), you may be able to stop the
   rollout and drain traffic away from the already-updated instances/pops instead of a full
   rollback -- this can mitigate impact in seconds and is worth checking before reaching for a
   slower full revert.

5. After mitigating, verify recovery against the original signal (error rate back under
   threshold, CPU/traffic back to baseline, latency normal) rather than assuming the rollback
   worked -- confirm on a dashboard or synthetic check, not just "the rollback command
   succeeded."

6. Keep the bad config/rule change itself (don't delete it) so it can be inspected afterward:
   what made it unsafe, whether it was tested for the failure mode that actually occurred (e.g.
   performance/backtracking, not just functional correctness), and whether it went through
   staged rollout or was pushed globally in one step.

7. Post-incident, write up a blameless summary within a short, fixed window (about 48 hours is a
   common target) and turn the fix into a structural safeguard rather than a one-off: require
   staged/canary rollout for this class of config change, add the missing test (e.g. performance
   testing for rules, not just match-correctness), or add an automated guardrail that blocks the
   specific bad pattern from being pushed again.
