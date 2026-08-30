# Security policy

## Supported versions

The latest v0.1.x release receives security fixes. Older development snapshots
are not supported.

## Report a vulnerability

Please use GitHub's **Security → Report a vulnerability** private advisory flow
for the FixYield repository. Do not open a public issue for an unpatched
vulnerability.

Include the affected version, platform, minimal reproduction, security impact,
and whether the issue requires untrusted JSON input. Do not include real repair
customer data, credentials, or proprietary inventory.

## Security boundaries

FixYield is offline and has no runtime dependencies. It treats scenario JSON as
untrusted boundary input, limits file size and model dimensions, rejects unknown
fields, escapes HTML report values, and refuses to overwrite an existing output
path.

FixYield does not establish that a part is electrically or mechanically safe.
SKU compatibility and every physical teardown remain the operator's
responsibility.
