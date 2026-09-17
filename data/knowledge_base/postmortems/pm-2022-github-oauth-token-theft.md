---
doc_id: pm-2022-github-oauth-token-theft
title: GitHub OAuth token theft leads to unauthorized downloads of private repositories (including npm)
category: security
source: "GitHub's public security alert, \"Security alert: Attack campaign involving stolen OAuth user tokens issued to two third-party integrators\" (github.blog/news-insights/company-news/security-alert-stolen-oauth-user-tokens/), paraphrased, not verbatim"
---
In mid-April 2022, GitHub's security team detected unauthorized access to its npm production
infrastructure that had been carried out using a compromised AWS API key. Investigating that
access led GitHub to discover a broader pattern: an attacker had obtained stolen OAuth user
tokens that had been issued to two third-party integrations — the Heroku Dashboard and Travis
CI — and was using those tokens to authenticate as those apps and download the contents of
private repositories belonging to organizations that had authorized them, npm's own
organization included.

GitHub was explicit that the tokens themselves were not stolen from GitHub's own systems; GitHub
does not store these OAuth tokens in a directly usable form. That points to the compromise having
originated on the Heroku or Travis CI side rather than through any vulnerability in GitHub's own
infrastructure — GitHub's public statement is somewhat vague on the precise mechanism of how the
tokens were obtained, so this summary does not speculate further than what was disclosed. Once in
possession of valid tokens, the attacker's behavior suggested they were selectively listing and
cloning private repositories and mining their contents for additional secrets or credentials that
could be used to move further into victim organizations' other systems.

Impact was described as affecting "dozens of organizations," including GitHub's own npm
infrastructure; GitHub stated it found no evidence that its own GitHub.com systems were breached
or that any published packages were tampered with. Response, once the pattern was identified on
April 12, 2022, moved quickly: GitHub notified Heroku and Travis CI, both of which revoked the
OAuth tokens tied to the affected applications, and GitHub separately revoked tokens associated
with its own internal use of those apps. Direct notifications to affected organizations went out
over the following two weeks (through April 27), advising them to review authorized OAuth
applications, audit logs, and rotate any secrets that might have been present in the exposed
repositories.

Category: security (third-party OAuth token theft/compromise leading to unauthorized private
repository access). Impact: confirmed unauthorized data access across dozens of organizations,
duration and root-of-theft on the third-party side left unclear in public disclosures — rated
high severity given the supply-chain-adjacent nature (npm) and the risk of harvested secrets
enabling further compromise, though GitHub reported no evidence of code tampering.
