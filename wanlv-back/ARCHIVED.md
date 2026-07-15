# Archived Java Backend

Status: archived in place on 2026-07-13.

This Spring Boot project is retained only as a historical/reference implementation. It is not part of the runtime chain, must not be started for local or production service traffic, and must not receive new business features or schema changes.

The active backend is `../python-back` on port 8081. The active runtime chain is `wanlv-web -> python-back -> wanlv-agent`.

Keeping the project in its original path preserves Git history and makes Java/Python parity review straightforward. Any future removal should be a dedicated repository-history cleanup, not an application migration step.
