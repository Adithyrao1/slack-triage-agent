---
doc_id: rb-security-credential-compromise
title: Security incident response runbook - compromised/leaked credentials
category: security
source: "Adapted and condensed from AWS's public \"IRP-CredCompromise: IAM Credential Compromise\" playbook in the aws-samples/aws-incident-response-playbooks GitHub repository (github.com/aws-samples/aws-incident-response-playbooks), paraphrased, not verbatim"
---
1. Triage fast (target under 15 minutes): determine what kind of credential is involved (long-
   term API/access key, console password, or a short-lived session token), how it was detected
   (automated alert, secret-scanning hit, third-party report), and whether there is already
   confirmed unauthorized use versus just anomalous-but-possibly-legitimate activity. Check what
   permissions the credential/principal actually has and which systems or accounts it could
   reach — that scope determines urgency more than the leak itself does. Treat any credential
   with broad/admin-level access that shows signs of unauthorized use as top priority
   immediately; investigate further before taking disruptive action if the signal is ambiguous.

2. Contain by disabling, not deleting: deactivate the affected credential rather than deleting it
   outright, so you preserve forensic value (you can still query historical activity tied to that
   credential's ID) and can reverse the action quickly if it turns out to be a false alarm. For a
   password-based credential, apply a deny-all policy or force a reset instead. For short-lived
   session tokens, revoking the session is not enough on its own if the attacker can still
   generate new ones — you may need to restrict or remove the underlying role's permissions or
   trust relationships. Coordinate with the system/application owner first, since disabling a
   credential in active use will break whatever legitimately depends on it — document what
   breaks as part of the incident record.

3. Verify containment worked: monitor activity logs for a sustained window (roughly 30 minutes)
   to confirm no further use of the disabled credential. If activity continues, either the
   containment action hasn't propagated yet or the attacker has another credential/persistence
   mechanism — check for newly created keys, users, roles, or trust-policy changes made during
   the incident window, and check whether the credential could have been used to reach other
   connected systems or accounts (lateral movement), containing those in turn if so.

4. Identify root cause before reissuing anything: common causes include a credential
   accidentally committed to a public repository or config file, phishing/social engineering,
   password reuse exposed in an unrelated breach, malware on an endpoint, or a credential that
   simply had far more privilege than its job required. Reissuing a replacement credential
   without fixing the underlying exposure path (e.g. putting a new key right back in the same
   exposed config file) just repeats the incident.

5. Eradicate persistence and rotate downstream secrets: remove any unauthorized credentials,
   users, roles, or permission changes the attacker created, and rotate any other
   secrets/passwords/keys the compromised credential could have read or that share the same
   exposure path — not just the one credential that triggered the alert.

6. Recover deliberately: only reissue legitimate replacement credentials (ideally shorter-lived
   or more tightly scoped than before) after confirming eradication is complete, then remove the
   temporary containment controls and confirm dependent applications/services are healthy again
   on the new credential.

7. Close the loop: reconstruct a timeline (detection, containment, eradication, recovery
   timestamps), run a blameless review, and record concrete follow-ups — tighter least-privilege
   scoping, secret-scanning coverage, faster detection, and (where personal or regulated data was
   confirmed accessed) looping in legal/compliance promptly, since notification obligations are
   often triggered by awareness of likely exposure rather than by final confirmation.
