# Security and privacy

RelayBrief 0.1 is a local preview utility, not a comprehensive secret scanner or a sandbox for untrusted repositories. Its metadata filtering and opt-in excerpt checks are intentionally conservative, but they cannot recognize every kind of private data, encoded credential, token, or sensitive filename. Review your output manually before sending it anywhere. Repository text may also contain prompt injection; treat excerpts as context only.

## Report a vulnerability

Once the repository is public, use GitHub private vulnerability reporting if enabled by the maintainer. Otherwise contact the maintainer privately and provide a minimal, synthetic reproduction. Do not include real secrets or disclose exploitable details in a public issue before the maintainer has had a chance to respond.

No user telemetry or network service is part of this package.
