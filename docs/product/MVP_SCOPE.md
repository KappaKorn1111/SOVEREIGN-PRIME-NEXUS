# SOVEREIGN PRIME NEXUS™ — MVP Scope

**Status:** Normative MVP / non-MVP boundary  
**Companion documents:** [PRODUCT_CHARTER.md](./PRODUCT_CHARTER.md), [GLOSSARY.md](./GLOSSARY.md), [ADR-0001](../decisions/ADR-0001-product-boundary.md)  
**Repository reality check:** As of charter adoption, **no MVP runtime components are implemented**. Rows marked *Planned* are acceptance targets for the MVP milestone. Rows marked *Present* must match actual repository contents (currently: product documentation only).

**First implementation target:** a **Linux-first**, **self-hosted** platform (one Python control plane, multiple Rust execution nodes, PostgreSQL metadata, isolated OCI workloads, signed modules, policy-governed execution, admin UI, audit logging, recovery workflows).

---

## 1. Current repository inventory

| Item | Status in repository |
|------|----------------------|
| Product charter documentation (`docs/product/*`, `docs/decisions/ADR-0001-*`) | Present after this documentation change |
| Bootstrap `README.md` | Present (title only; not an operator guide) |
| Python control plane (FastAPI) | **Not present** |
| Rust node agent | **Not present** |
| PostgreSQL schema / migrations | **Not present** |
| OCI isolation integration | **Not present** |
| Module signing / verification pipeline | **Not present** |
| Administrative web UI | **Not present** |
| Audit logging implementation | **Not present** |
| Recovery workflows (code + runbooks) | **Not present** |
| CI, linters, lockfiles, release signing | **Not present** (documentation consistency tests may exist without constituting the platform MVP) |

Any future document that describes the above as “complete” or “shipping” without corresponding code **violates** product accuracy rules.

---

## 2. Major platform components and responsibilities

| Component | Language / tech | Responsibility | MVP? |
|-----------|-----------------|----------------|------|
| **Control plane** | Python, FastAPI | Authenticated APIs, orchestration requests, admin HTML UI, metadata reads/writes via DB access layer, reporting | Yes (planned) |
| **Admin web interface** | Server-rendered Python templates | Operator administration: nodes, modules, policies, runs, audit views | Yes (planned) |
| **Metadata store** | PostgreSQL | Durable identities, policies, module registry metadata, run records, audit event storage | Yes (planned) |
| **Node agent** | Rust (Tokio) | Node identity, plane communication, local verify-before-execute, policy enforcement validation, isolation supervision | Yes (planned) |
| **Plane↔node channel** | gRPC (protobuf) **or** authenticated Unix-domain sockets (ADR required) | Authenticated command/event exchange; no unsigned trust | Yes (planned; protocol ADR open) |
| **Module registry** | Control plane + storage references | Track module identity, version, signature metadata, eligibility | Yes (planned) |
| **Signature verification** | Rust path, vetted crypto libraries | Verify module signatures before execution; fail closed | Yes (planned) |
| **Policy evaluation / enforcement** | Policy definition in plane; **enforcement validated in Rust** | Authorize who/what/where/how a module may run | Yes (planned) |
| **Isolation supervisor** | Rust + rootless OCI runtime (Podman/crun class) | Start/stop/supervise isolated workloads; never invent a sandbox | Yes (planned) |
| **Audit log writer** | Structured logs + durable DB (or append store) | Record security-relevant events; **not** claimed WORM/tamper-proof in MVP | Yes (planned) |
| **Recovery workflows** | Runbooks + control-plane/agent support | Node re-enrollment, interrupted run handling, control-plane restart safety | Yes (planned) |
| **CLI tooling** | Rust preferred for enforcement-adjacent ops | Operator/dev tooling for enroll, status, signed publish helpers | Stretch within MVP if time-boxed; otherwise first post-MVP |
| **Release / signing CI** | CI + signed artifacts | Locked deps, tests, reproducible builds, signed platform artifacts | Yes (planned as MVP exit criteria) |
| **Hardware attestation** | — | TPM/remote attestation | **Out of MVP** |
| **Immutable audit backend** | External WORM / object-lock | Tamper-evident or tamper-proof storage | **Out of MVP** |
| **Multi-region HA control plane** | — | Active-active / automatic failover topology | **Out of MVP** |
| **Non-Linux nodes** | — | Windows/macOS agents | **Out of MVP** |

---

## 3. In-MVP capabilities (acceptance targets)

These must be implemented and tested before declaring the MVP milestone complete:

1. **Single Python control plane** serving API + server-rendered admin UI.
2. **Multiple Rust-managed execution nodes** enrollable under that plane.
3. **PostgreSQL** for durable metadata (identities, policies, modules, runs, audit records).
4. **Signed modules** with **verify-before-execute** on the Rust path.
5. **Policy-governed execution** where Rust independently validates authorization; Python cannot bypass the gate.
6. **Rootless OCI isolation** via Podman/crun (or ADR-approved equivalent)—no custom sandbox.
7. **Administrative web interface** for core operator tasks (node, module, policy, run, audit).
8. **Structured audit logging** for security-critical actions (durable; honesty: not tamper-proof).
9. **Recovery workflows** documented and mechanically supported for: control-plane restart, node reconnect/re-enroll, failed/interrupted run terminal states.
10. **Automated tests** covering deny paths and verify-before-execute.
11. **Locked dependencies**, **reproducible builds** (documented constraints), and **signed platform artifacts**.

---

## 4. Explicitly out of MVP (non-MVP)

### 4.1 Security / trust features deferred

- Hardware-backed attestation (TPM, measured boot claims)
- Tamper-proof / WORM audit storage and “immutable log” marketing claims
- Formal third-party certification / Common Criteria style evaluation
- Confidential computing (TEE) workload paths

### 4.2 Platform features deferred

- Multi-tenant SaaS hosted control plane
- Automatic multi-region active-active HA
- Windows / macOS execution nodes
- ARM64 as a supported production matrix (until ADR + CI)
- Marketplace / public module store
- Horizontal autoscaling of workloads as a product feature (operators may still scale nodes manually)
- Complex workflow DAGs / general-purpose workflow engine parity with Airflow/etc.
- JavaScript/TypeScript SPA or Node.js frontend stack (requires ADR exception)

### 4.3 Hard exclusions (not “later MVP”—product boundary)

- Custom cryptography implementations
- Custom container/sandbox runtimes replacing OCI
- Privileged isolation or enforcement executed from Python
- Agents that can grant themselves permissions
- Secrets committed to source, manifests, logs, fixtures, or plaintext database exports

---

## 5. Required production capabilities (post-MVP hardening)

Required for calling a deployment **production-ready** beyond MVP feature completeness (may overlap MVP exit criteria where noted):

| Capability | Notes |
|------------|-------|
| Threat model for plane↔node protocol | Documented; mitigations implemented |
| Backup / restore | PostgreSQL + config; tested restore drill |
| Node lifecycle | Drain, cordon, upgrade, decommission |
| Observability | Metrics + log retention guidance |
| Secret store integration | No secrets in repo; rotation story |
| Incident response | Playbooks using audit evidence |
| Capacity / failure testing | Multi-node denial and partition tests |
| SBOM / dependency advisories | Release pipeline hygiene |

---

## 6. First implementation target (architecture sketch)

```
┌─────────────────────────────────────────┐
│  Operators / Publishers / Auditors      │
│  (browser → server-rendered admin UI)   │
└───────────────────┬─────────────────────┘
                    │
         ┌──────────▼──────────┐
         │  Python control     │
         │  plane (FastAPI)    │─── PostgreSQL (metadata + audit)
         └──────────┬──────────┘
                    │ authenticated plane↔node channel
     ┌──────────────┼──────────────┐
     ▼              ▼              ▼
┌─────────┐   ┌─────────┐   ┌─────────┐
│ Rust    │   │ Rust    │   │ Rust    │
│ node    │   │ node    │   │ node    │
│ agent   │   │ agent   │   │ agent   │
└────┬────┘   └────┬────┘   └────┬────┘
     │             │             │
     ▼             ▼             ▼
 rootless OCI   rootless OCI   rootless OCI
 (Podman/crun)  (Podman/crun)  (Podman/crun)
```

This diagram is an **intent sketch**. No boxes are implemented until corresponding code exists.

---

## 7. Unresolved decisions (require later ADRs)

Cross-reference: [ADR-0001 § Unresolved decisions](../decisions/ADR-0001-product-boundary.md#unresolved-decisions-require-later-adrs).

| ID | Topic |
|----|-------|
| ADR-TBD | Plane↔node transport (gRPC vs authenticated UDS vs both) |
| ADR-TBD | Module signing scheme and key hierarchy (non-custom crypto) |
| ADR-TBD | Policy language / evaluation model |
| ADR-TBD | Identity & authentication for humans and services |
| ADR-TBD | Secret management backend |
| ADR-TBD | Linux distro / OCI runtime support matrix |
| ADR-TBD | Audit schema and retention |
| ADR-TBD | Artifact storage for module blobs |
| ADR-TBD | HA topology for control plane (post-MVP detail) |
| ADR-TBD | Exception process for any frontend JS framework (default: none) |

---

## 8. Consistency rules for authors

1. MVP vs non-MVP must remain explicit in every product doc update.
2. Do not mark a capability complete unless it exists in the repository and is tested.
3. Glossary terms in this file must match [GLOSSARY.md](./GLOSSARY.md).
4. Product boundary changes require updating ADR-0001 or a superseding ADR.
