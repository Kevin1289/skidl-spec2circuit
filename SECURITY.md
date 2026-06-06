# Security

## Reporting a vulnerability

Please report security issues privately via GitHub's **"Report a vulnerability"**
(Security → Advisories) rather than opening a public issue.

## Scope & expectations

`skidl-spec2circuit` is a research/benchmark tool, not a production service.

- **No secrets in the repo.** Do not commit `.env`, API keys, or credentials.
  These are excluded by `.gitignore`. The benchmark itself needs no credentials.
- **Untrusted input.** The live runner invokes `ngspice` on each task's SPICE
  netlist. Only run candidates you trust; treat a task directory as code you are
  about to execute.
- **Network.** Offline grading (`make run`, `make test`) makes no network calls.
  The dashboard loads only local, pre-generated assets.
