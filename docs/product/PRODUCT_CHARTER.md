# SOVEREIGN PRIME NEXUS™ — Product Charter

**Status:** Authoritative product definition (charter phase)  
**Audience:** Architecture, engineering, security, operations, and product leadership  
**Repository state at charter adoption:** The repository contains only bootstrap documentation (`README.md`) plus this product documentation set. No control plane, node agent, isolation runtime integration, database schema, administrative interface, signing pipeline, or automated CI is implemented yet. Capabilities below are **targets**, not shipped features, unless an entry is explicitly marked as present in the repository.

---

## 1. Product mission

SOVEREIGN PRIME NEXUS™ is a **Linux-first, self-hosted execution platform** that lets organizations run **signed, policy-governed workloads** across a fleet of **Rust-managed execution nodes**, under a single **Python control plane**, with durable metadata in **PostgreSQL**, **isolated OCI-based execution**, an **administrative web interface**, **audit logging**, and **operator recovery workflows**.

The platform exists to make **deny-by-default, fail-closed, least-privilege execution** the default operating mode for sensitive automation and workload orchestration—without requiring operators to invent sandboxes, cryptography, or privilege models.

---

## 2. Target users and organizations

### Primary organizations

- Security-conscious enterprises and regulated operators that must **self-host** execution infrastructure
- Platform / infrastructure teams that need **central policy** over what may run, where, and under which identity
- DevSecOps and SRE organizations that require **auditable execution** and recoverable failure modes

### Primary human roles

| Role | Need |
|------|------|
| Platform administrator | Install, configure, enroll nodes, manage identities and policies |
| Security / compliance officer | Review audit evidence, verify policy posture, investigate incidents |
| Workload / module publisher | Package, sign, and publish modules for authorized execution |
| Operator / SRE | Observe node health, drain/recover nodes, restore control-plane state |
| Auditor (read-only) | Inspect audit logs and configuration without mutating the system |

### Explicit non-targets (first release)

- Multi-tenant SaaS consumers of a vendor-hosted shared control plane
- Desktop / mobile end-user application hosts
- Organizations requiring non-Linux execution nodes in the first release

---

## 3. Primary use cases

1. **Enroll and manage execution nodes** under one control plane, with node identity and health visible to administrators.
2. **Publish signed modules** and refuse unsigned or unauthorized modules before any execution attempt.
3. **Authorize and schedule policy-governed runs** of modules on eligible nodes.
4. **Isolate each workload** using a proven rootless OCI runtime (Podman/crun or equivalent ADR-approved stack)—not a custom sandbox.
5. **Administer the platform** through a server-rendered administrative web interface (Python templates; no JS SPA unless a later ADR justifies it).
6. **Audit security-relevant events** (authz decisions, policy changes, module publishes, run lifecycle, recovery actions) via structured, durable logs.
7. **Recover** from node loss, control-plane restart, and interrupted runs using documented recovery workflows.

---

## 4. System actors

| Actor | Kind | Responsibility |
|-------|------|----------------|
| **Control plane** | Python (FastAPI) service | API, orchestration, admin UI, metadata access, reporting; **never** performs privileged isolation or cryptographic enforcement itself |
| **Execution node agent** | Rust process on each node | Local policy enforcement validation, module verification gate, isolation supervision, node↔plane protocol, least-privilege local operations |
| **PostgreSQL** | Database | Durable metadata: identities, policies, module registry references, run records, audit event persistence |
| **Module** | Signed artifact | Versioned, signed package eligible for policy evaluation before execution |
| **Policy engine (enforcement path)** | Rust-validated path | Independently validates authorization and execution constraints; Python may prepare/request, Rust enforces |
| **OCI isolation runtime** | External (Podman/crun class) | Rootless container isolation for workloads |
| **Administrator / operator** | Human | Configures, authorizes, recovers |
| **Publisher** | Human or CI identity | Signs and submits modules |
| **Audit consumer** | Human or SIEM sink | Reads structured audit output |

---

## 5. Security objectives

1. **Deny by default** — no module, node action, or API mutation proceeds without explicit authorization.
2. **Fail closed** — verification, policy, or isolation failures refuse execution; degraded “best effort” run modes are forbidden for security gates.
3. **Least privilege** — control plane, node agent, workload, and database roles hold only required permissions.
4. **No execute-before-verify** — signature and authorization checks complete before module execution begins.
5. **No self-granted privilege** — a node agent or module cannot expand its own permissions.
6. **Privilege boundary** — privileged / isolation / enforcement operations are not performed from Python; Rust (and the OCI runtime under its supervision) owns enforcement.
7. **No custom cryptography** — use vetted libraries and platform/OS facilities only.
8. **Secret hygiene** — secrets never appear in source, manifests, logs, fixtures, or database *values that are logged or exported as plaintext*; secret material is referenced via external secret stores / OS mechanisms (exact store: later ADR).
9. **Honest claims** — do not claim hardware-backed attestation or tamper-proof logging unless those capabilities are implemented and verified in-repo.

---

## 6. Trust assumptions

| Assumption | Implication |
|------------|-------------|
| Operators control the host OS images and root/privileged access on nodes | Compromised host root can defeat local isolation; platform assumes honest host admins for MVP |
| PostgreSQL and its credentials are protected by the deployer | Metadata and audit integrity depend on DB and backup integrity |
| Signing keys are held outside the repository and protected by the publisher | Stolen signing keys undermine module authenticity |
| Network between control plane and nodes is attacker-reachable unless hardened | Mutual authentication and authorization of the plane↔node channel is required (protocol ADR pending) |
| OCI runtime (Podman/crun class) correctly implements isolation for the configured profile | Platform does not invent a competing sandbox |
| Python control plane is untrusted for enforcement | All security-critical checks are independently enforced/validated on the Rust path |

**Out of trust for MVP:** untrusted multi-tenant co-tenants on the same node without strong isolation profiles; hostile root on the node; supply-chain compromise of the OCI runtime itself beyond signature/version pinning practices defined later.

---

## 7. Deployment assumptions

- **Self-hosted** single logical control plane (HA topology is a post-MVP production hardening topic; see MVP scope).
- **One PostgreSQL** deployment (or HA pair under operator management) for durable metadata.
- **Multiple execution nodes**, each running the Rust node agent with rootless OCI isolation available.
- Operators provide TLS (or equivalent) termination / network policy as part of deployment; exact certificate lifecycle is an unresolved ADR.
- Artifacts (agents, modules, release packages) are intended to be **signed** for production; signing pipeline is an MVP build target, not present at charter adoption.

---

## 8. Supported operating systems (first release)

| Component | First-release OS support |
|-----------|--------------------------|
| Control plane | Linux (x86_64); specific distro matrix TBD by ADR |
| Execution nodes | Linux (x86_64) with rootless Podman/crun (or ADR-approved equivalent) |
| Administrative clients | Modern evergreen browsers against server-rendered HTML |
| macOS / Windows nodes | **Out of scope** for first release |
| ARM64 Linux | Deferred pending ADR and CI capacity |

---

## 9. MVP capabilities (summary)

See [MVP_SCOPE.md](./MVP_SCOPE.md) for the normative MVP / non-MVP split.

MVP targets (planned, not yet implemented):

- Python FastAPI control plane with server-rendered admin UI
- Rust node agents on multiple Linux nodes
- PostgreSQL-backed durable metadata
- Signed modules + verify-before-execute
- Policy-governed execution with Rust enforcement validation
- Rootless OCI isolation via proven runtime
- Structured audit logging (durable; **not** claimed tamper-proof)
- Operator recovery workflows for common failure modes
- Automated tests, locked dependencies, reproducible builds, signed release artifacts (as the codebase lands)

---

## 10. Explicitly out-of-scope capabilities

Normative list lives in [MVP_SCOPE.md](./MVP_SCOPE.md). High-level exclusions:

- Custom sandbox / in-house container runtime
- Custom cryptography
- Hardware-backed attestation (until implemented and verified)
- Tamper-proof / WORM audit storage (until external immutable storage is implemented)
- JavaScript/TypeScript SPA frontends (unless justified by ADR)
- Non-Linux execution nodes in first release
- Multi-tenant SaaS control plane
- Agent self-elevation or Python-side privileged isolation

---

## 11. Required production capabilities

Beyond MVP acceptance, a production-ready deployment is expected to include (targets; tracked as post-MVP hardening unless pulled into MVP by later ADR):

- Documented threat model and security review of plane↔node protocol
- Backup/restore runbooks for PostgreSQL and critical configuration
- Node drain / cordon and rolling upgrade procedures
- Dependency pinning and SBOM / signed artifact verification in release CI
- Structured observability (logs/metrics) with retention guidance
- Secret management integration (no secrets in repo or plaintext DB exports)
- Capacity and failure-mode testing for multi-node execution
- Incident response playbooks tied to audit evidence

---

## 12. Glossary

Platform terminology is defined in [GLOSSARY.md](./GLOSSARY.md). That file is normative for term meanings used across product and ADR documents.

---

## 13. Success metrics

| Metric | Intent |
|--------|--------|
| **Unauthorized execution rate** | Zero successful executions that bypass signature or policy gates in tested scenarios |
| **Policy deny correctness** | Denied runs never start the OCI workload in automated tests |
| **Audit completeness** | Security-critical actions produce durable audit records with required fields |
| **Recovery success** | Documented recovery procedures restore control plane and node enrollment after simulated failure |
| **Reproducible release** | Release builds are bit-reproducible or explainably equivalent under documented constraints |
| **Time-to-safe-reject** | Unsigned / unauthorized modules are rejected before isolation start |
| **Operational clarity** | Administrators can enroll a node, publish a module, run under policy, and inspect audit without undocumented steps |

Baseline numeric SLOs will be set once implementation and load-test harnesses exist; until then these metrics are **acceptance intents**, not measured production SLOs.

---

## 14. Non-functional requirements

| Area | Requirement |
|------|-------------|
| Security | Deny-by-default, fail-closed, least privilege; Rust-validated enforcement path |
| Reliability | Control plane and agents prefer safe refusal over silent continuation on error |
| Observability | Structured logging; correlation IDs for run lifecycle (exact schema ADR later) |
| Maintainability | Clear Python/Rust boundary; no privileged ops from Python |
| Portability | Linux-first; distro matrix via ADR |
| Performance | Node agent path optimized for enforcement and isolation supervision; control plane optimized for correctness and operability over micro-optimizations |
| UX | Server-rendered admin UI; progressive enhancement only as needed |
| Compliance posture | Auditable decisions; no false “tamper-proof” or “attested” claims |

---

## 15. Initial release criteria

The **initial product release** (first tagged platform release usable by an operator for the Linux self-hosted MVP) requires:

1. Charter documents (this set) accepted and consistent.
2. Implemented MVP capabilities listed as **In MVP** in [MVP_SCOPE.md](./MVP_SCOPE.md), with automated tests covering security gates (verify-before-execute, policy deny, no Python privileged isolation).
3. ADR-0001 product boundary accepted; unresolved ADRs listed there either resolved or explicitly deferred with owners.
4. Locked dependencies for Python and Rust components; CI running format, lint, typecheck/compile, and tests.
5. Signed release artifacts for platform components (agent, control plane package) using non-custom cryptography.
6. Operator documentation: install, enroll node, publish module, run under policy, audit inspection, recovery.
7. No documentation claiming unimplemented features as complete.

**Charter-phase gate (this change):** items 1 and the documentation portions of 3 and 7 only. Implementation items remain unmet until code lands.

---

## 16. Document control

| Field | Value |
|-------|-------|
| Normative companions | [MVP_SCOPE.md](./MVP_SCOPE.md), [GLOSSARY.md](./GLOSSARY.md), [ADR-0001](../decisions/ADR-0001-product-boundary.md) |
| Claims rule | Repository inspection overrides marketing language; absence of code means “planned” |
| Change process | Material scope changes require ADR updates and MVP_SCOPE revision |
