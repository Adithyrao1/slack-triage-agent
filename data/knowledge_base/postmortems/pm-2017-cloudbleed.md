---
doc_id: pm-2017-cloudbleed
title: Cloudflare "Cloudbleed" memory-leak bug exposes fragments of other customers' traffic
category: security
source: "Cloudflare's public incident report, \"Incident report on memory leak caused by Cloudflare parser bug\" (blog.cloudflare.com/incident-report-on-memory-leak-caused-by-cloudflare-parser-bug/), paraphrased, not verbatim"
---
In February 2017, a Google Project Zero researcher reported to Cloudflare that some of its edge
servers were occasionally returning raw fragments of server memory inside otherwise normal HTML
responses. Because Cloudflare terminates HTTPS traffic for a huge number of unrelated customer
sites on shared infrastructure, that leaked memory could contain data left over from a completely
different customer's request — things like authentication cookies, HTTP headers, or pieces of
private page content.

The underlying cause was a boundary-check mistake in a parser (generated from a Ragel grammar)
used by several edge-side HTML-rewriting features, such as automatic HTTPS rewriting and email
obfuscation. A pointer that should have stopped exactly at the end of a buffer was allowed to run
past it under certain malformed-markup conditions, pulling in adjacent memory. This bug had
reportedly existed in the codebase for a long time without being triggered; an unrelated internal
change to how buffers were handled apparently made the latent bug newly reachable, which is why
the leaking only started happening in the months leading up to discovery.

Cloudflare has stated the flaw was triggered roughly 1-in-3.3-million requests, with the highest-
risk window being about a week in mid-February 2017 just before it was found and fixed. The
company reported it did not find evidence of exposed SSL private keys or, in the sample it
examined, of exposed passwords or payment data, but it did confirm leaked internal headers and
customer session cookies, and some leaked fragments had already been cached by search engines.
Response was fast: the vulnerable features were disabled within under an hour of the report, a
full patch was rolled out globally within about seven hours, and the following days were spent
working with search engines to purge cached copies of the leaked data.

Category: security (a memory-safety/parser bug causing cross-customer data leakage). Impact: no
confirmed large-scale misuse was identified, but the exposure affected many sites across
Cloudflare's shared edge network for several months, with the acute risk period concentrated in
about a six-day window — reported at high severity given the scale of shared infrastructure
involved, even though confirmed harm appears to have been limited.
