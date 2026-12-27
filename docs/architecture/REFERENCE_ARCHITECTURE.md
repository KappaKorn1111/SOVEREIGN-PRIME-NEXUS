# SOVEREIGN PRIME NEXUS™ — Reference Architecture

**Status:** Normative reference architecture (documentation phase)  
**Audience:** Architecture, engineering, security, DevSecOps, QA  
**Companions:** [COMPONENT_BOUNDARIES.md](./COMPONENT_BOUNDARIES.md), [DATA_FLOWS.md](./DATA_FLOWS.md), [DEPLOYMENT_TOPOLOGY.md](./DEPLOYMENT_TOPOLOGY.md), [ADR-0003](../decisions/ADR-0003-python-rust-boundary.md), [ADR-0002](../decisions/ADR-0002-security-boundaries.md), [ADR-0001](../decisions/ADR-0001-product-boundary.md), [TRUST_BOUNDARIES.md](../security/TRUST_BOUNDARIES.md), [PRODUCT_CHARTER.md](../product/PRODUCT_CHARTER.md)  
**Repository status:** This document describes the **intended** architecture. As of adoption, the repository contains product charter docs, security docs, and this architecture set. **No control plane, node agent, isolation integration, database schema, admin UI, signing pipeline, or runtime CI enforcement is implemented.** Capabilities below are **planned** unless repository evidence shows otherwise. No capability is claimed as shipped.

---

## 1. Purpose

Define a single, unambiguous reference architecture for SOVEREIGN PRIME NEXUS™ so that implementation cannot invent privilege relationships, blur Python/Rust ownership, require a frontend framework, or claim unimplemented security properties.

This document covers all twelve required architectural topics:

1. Component boundaries  
2. Data flows  
3. Control flows  
4. Trust boundaries  
5. Failure domains  
6. Deployment topology  
7. Local development topology  
8. Production topology  
9. Python/Rust ownership  
10. API and IPC boundaries  
11. Storage ownership  
12. Security enforcement locations  

Normative detail for boundaries, flows, and topologies lives in the companion files linked above. ADR-0003 is normative for the Python/Rust privilege split.

---

## 2. Architectural principles (binding)

| Principle | Normative rule |
|-----------|----------------|
| Deny by default | No module, node action, or API mutation proceeds without explicit authorization (`SR-GEN-001`) |
| Fail closed | Verification, policy, isolation, auth, or transport failures refuse the operation (`SR-GEN-002`) |
| Least privilege | Plane, agent, workload, and database roles hold only required permissions (`SR-GEN-003`) |
| Verify-before-execute | Signature and authorization complete before OCI start (`SR-GEN-004`) |
| No self-grant | No agent may grant itself permissions (`SR-GEN-005`) |
| No Python privilege | No privileged operation from Python directly (`SR-GEN-006`) |
| Rust enforcement | Security-critical enforcement independently validated by Rust (`SR-GEN-007`); **Python cannot bypass Rust enforcement** (`SR-GEN-008`) |
| No custom cryptography | Vetted libraries and OS facilities only (`SR-GEN-009`) |
| Secret hygiene | Never place secrets in source code, manifests, logs, test fixtures, or database records (`SR-GEN-010`) |
| Honest claims | No hardware-backed attestation or tamper-proof logging claims without implementation (`SR-GEN-011`, `SR-GEN-012`) |
| No SPA default | Administrative UI is server-rendered HTML with Python templates; no JS/TS/Node frontend framework is required (`SR-CP-002`, ADR-0001) |

---

## 3. Component catalog (all 13)

Every component has **exactly one primary ownership**. Dual-ended transports name a primary security owner and a secondary adapter owner without splitting enforcement authority.

| # | Component | Primary ownership | One-line responsibility |
|---|-----------|-------------------|-------------------------|
| 1 | **Sovereign Execution Core** | Rust | Node-local execution gate: verify-before-execute sequencing, run lifecycle on the node, refusal of unauthorized starts |
| 2 | **Prime Isolation Fabric** | Rust | Isolation supervision via allowlisted rootless OCI runtime (Podman/crun class); never a custom sandbox |
| 3 | **NEXUS Network Matrix** | Rust | Plane↔node transport security and node-side protocol server; remote mTLS gRPC; authenticated UDS same-host only |
| 4 | **Trusted Runtime Authority** | Rust | Authoritative policy/authorization and signature-outcome validation that gates execution |
| 5 | **Sovereign Control Plane** | Python | FastAPI APIs, metadata access, reporting; emits run *requests*, never unilateral execution grants |
| 6 | **Prime Orchestration Engine** | Python | Scheduling, eligibility selection, run-state machines in the plane; requests only |
| 7 | **Sentinel Intelligence Layer** | Python | Structured audit event assembly, observability queries, operator investigation views (durable, not tamper-proof) |
| 8 | **Continuity and Resilience Fabric** | Python | Recovery workflows, restart safety, interrupted-run terminalization, re-enrollment orchestration |
| 9 | **Administrative UI** | Python | Server-rendered HTML (Python templates); progressive enhancement only; no SPA framework required |
| 10 | **PostgreSQL** | PostgreSQL | Durable metadata and audit event storage; secret **references/handles only**—never secret values |
| 11 | **Artifact storage** | External | Content-addressed module/platform blob store; plane holds references; verification digests enforced in Rust |
| 12 | **Execution nodes** | Rust | Linux hosts running the Rust node agent stack (components 1–4) and an allowlisted OCI runtime |
| 13 | **External identity and key-management providers** | External | Human/service IdP and secret/key backends; concrete products deferred to a later ADR; must satisfy `SR-ID-*` / `SR-GEN-010` |

Glossary alignment: “Control plane” in product docs maps to **Sovereign Control Plane** plus its plane-side engines (orchestration, Sentinel, Continuity, Admin UI). “Node agent” maps to the Rust stack on an **Execution node** (Sovereign Execution Core, Trusted Runtime Authority, Prime Isolation Fabric, NEXUS Network Matrix node side).

---

## 4. System context (Mermaid)

```mermaid
flowchart TB
  subgraph External["External / operator-provided"]
    IdP["External identity and key-management providers"]
    Art["Artifact storage"]
    Ops["Operators / Publishers / Auditors"]
  end

  subgraph PlaneHost["Control-plane host"]
    UI["Administrative UI\n(Python templates)"]
    CP["Sovereign Control Plane\n(Python FastAPI)"]
    Orch["Prime Orchestration Engine\n(Python)"]
    Sent["Sentinel Intelligence Layer\n(Python)"]
    Cont["Continuity and Resilience Fabric\n(Python)"]
    PG[("PostgreSQL")]
  end

  subgraph NodeHost["Execution node host"]
    Net["NEXUS Network Matrix\n(Rust node server)"]
    TRA["Trusted Runtime Authority\n(Rust)"]
    SEC["Sovereign Execution Core\n(Rust)"]
    PIF["Prime Isolation Fabric\n(Rust)"]
    OCI["Rootless OCI runtime\n(Podman/crun class)"]
    WL["Workload container\n(untrusted)"]
  end

  Ops -->|HTTPS TB-01 / TB-08| UI
  Ops --> CP
  UI --> CP
  CP --> Orch
  CP --> Sent
  CP --> Cont
  CP -->|TB-03 SQL| PG
  CP -->|refs only| Art
  CP -->|plane client| Net
  IdP -.->|AuthN refs / secret handles| CP
  IdP -.->|node creds out of band| Net
  Net -->|TB-04 mTLS gRPC or same-host UDS| CP
  Net --> TRA
  TRA --> SEC
  SEC --> PIF
  PIF -->|TB-05| OCI
  OCI -->|TB-06| WL
```

No box is implemented until corresponding code exists in the repository.

---

## 5. Component boundaries

See [COMPONENT_BOUNDARIES.md](./COMPONENT_BOUNDARIES.md) for normative responsibilities, interfaces, and non-responsibilities per component.

Summary rules:

- Plane components (5–9) **must not** invoke OCI runtimes, decide cryptographic verify success that alone starts workloads, or mutate host isolation knobs (`SR-CP-007`).
- Rust components (1–4, 12) own all privileged / enforcement actions; every privileged action **terminates in Rust enforcement**.
- PostgreSQL (10) never stores secret **values** (`SR-GEN-010`, TB-03).
- Artifact storage (11) holds blobs; trust decisions use digests + signatures validated by Trusted Runtime Authority.
- External IdP/KMS (13) supplies identity and secret material via references; the platform never persists secret values in DB records.

---

## 6. Data flows

See [DATA_FLOWS.md](./DATA_FLOWS.md).

Primary data classes:

| Data class | Producer | Store | Consumer | Secret values allowed? |
|------------|----------|-------|----------|------------------------|
| Identity metadata (non-secret) | Plane / IdP sync | PostgreSQL | Plane, Sentinel | No secret values |
| Policy documents | Plane / Admin UI | PostgreSQL | Plane (intent); Rust TRA (validation) | No |
| Module registry metadata + digests | Plane / publishers | PostgreSQL + artifact refs | Rust verify path | No |
| Run intents / lifecycle | Orchestration Engine | PostgreSQL | Node via Network Matrix | No |
| Audit events | Plane + node-reported outcomes | PostgreSQL (durable) | Sentinel / auditors | No secrets in payloads |
| Secret handles | IdP/KMS | External store only | Plane/agent via APIs | Values never in DB/logs |

---

## 7. Control flows

Normative execution control flow (planned):

1. Authenticated operator/API client submits a run request (TB-01 / TB-08).  
2. Sovereign Control Plane authorizes the *API* action; Prime Orchestration Engine records a run **intent** in PostgreSQL.  
3. Plane emits a run request over NEXUS Network Matrix (TB-04).  
4. Trusted Runtime Authority independently validates signature, policy/authorization, and isolation profile.  
5. Sovereign Execution Core sequences verify-before-execute; on any failure → **fail closed**, no OCI start.  
6. Prime Isolation Fabric starts an allowlisted rootless OCI workload only after gates succeed (TB-05).  
7. Outcomes return to the plane; Sentinel records durable audit events (not tamper-proof).  

**Invariant:** A plane-side allow, DB flag, or admin override that is not independently validated by Rust **must not** result in workload start (`SR-GEN-008`, TB-02).

```mermaid
sequenceDiagram
  participant Admin as Admin UI / API
  participant CP as Sovereign Control Plane
  participant Orch as Orchestration Engine
  participant PG as PostgreSQL
  participant Net as NEXUS Network Matrix
  participant TRA as Trusted Runtime Authority
  participant SEC as Sovereign Execution Core
  participant PIF as Prime Isolation Fabric

  Admin->>CP: Authenticated run request
  CP->>CP: API AuthN/AuthZ (TB-01/TB-08)
  CP->>Orch: Schedule intent
  Orch->>PG: Persist run intent
  CP->>Net: Run request (not a grant)
  Net->>TRA: Deliver request (TB-04 AuthN/AuthZ)
  TRA->>TRA: Verify signature + policy + profile
  alt Gate failure
    TRA-->>Net: Deny (fail closed)
    Net-->>CP: Refusal
    CP->>PG: Terminal denied / failed
  else Gates pass
    TRA->>SEC: Authorized execute
    SEC->>PIF: Start allowlisted rootless OCI
    PIF-->>SEC: Outcome
    SEC-->>Net: Result
    Net-->>CP: Result
    CP->>PG: Terminal state + audit
  end
```

---

## 8. Trust boundaries

Architecture maps to existing trust boundary IDs (do not redefine):

| Trust boundary | Architecture crossing |
|----------------|----------------------|
| TB-01 | Untrusted network → Sovereign Control Plane / Administrative UI |
| TB-02 | Sovereign Control Plane (Python) → Trusted Runtime Authority / Sovereign Execution Core (Rust) |
| TB-03 | Sovereign Control Plane → PostgreSQL |
| TB-04 | NEXUS Network Matrix (remote mTLS gRPC **or** authenticated UDS same-host only) |
| TB-05 | Prime Isolation Fabric → OCI runtime / workload start |
| TB-06 | Workload → Host / node agent |
| TB-07 | Publisher → Module registry / Artifact storage ingest |
| TB-08 | Human/service clients → Administrative UI / API identity |
| TB-09 | CI/release → Deployed plane/agent/module artifacts |
| TB-10 | Audit export (Sentinel) → External consumers |

Authoritative detail: [TRUST_BOUNDARIES.md](../security/TRUST_BOUNDARIES.md), [ADR-0002](../decisions/ADR-0002-security-boundaries.md).

---

## 9. Failure domains

| Failure domain | Components | Fail-closed behavior | Partition | Crash | Recovery |
|----------------|------------|----------------------|-----------|-------|----------|
| FD-PLANE | Control Plane, Orchestration, Sentinel, Continuity, Admin UI | Refuse mutating API if AuthN/AuthZ or dependency checks fail | Stop issuing new remote run requests; do not invent “offline allow” | Process restart; intents reconciled from PostgreSQL | Continuity Fabric: restart-safe terminalization |
| FD-DB | PostgreSQL | Plane fails closed on DB unavailability for durable writes that security requires | Read-only degradation only where explicitly safe; no unverified execute | Restore from operator backups (`SR-DL-001`) | Continuity + operator runbooks |
| FD-NET | NEXUS Network Matrix | Auth/integrity failure → drop connection; no execute | Node refuses runs lacking fresh validated policy/artifact material as configured | Reconnect with mutual auth; no self-grant | Re-enrollment via Continuity + Rust identity |
| FD-NODE | Execution Core, TRA, Isolation Fabric, Execution node | Any gate failure → no OCI start | Isolated node does not trust unverified plane messages | Agent restart; local in-flight runs fail closed to terminal states | Continuity workflows + node re-enroll |
| FD-ISO | Prime Isolation Fabric + OCI | Unsafe profile / missing runtime → refuse start | N/A (local) | Supervisor marks run failed; no retry-as-success | Operator drain; do not weaken profiles |
| FD-ARTIFACT | Artifact storage | Missing/mismatched digest → deny verify | Plane may be unable to publish; nodes deny incomplete artifacts | Retry fetch; never skip verify | Re-publish signed artifacts |
| FD-IDP | External identity / KMS | Auth failures deny access | Plane refuses login/mutate without IdP; agents refuse without valid creds | Rotate via external provider; no secrets written to DB | Continuity + IdP/KMS runbooks |

Degraded “best effort” execution that skips signature or policy gates is **forbidden**.

---

## 10. Deployment topology

See [DEPLOYMENT_TOPOLOGY.md](./DEPLOYMENT_TOPOLOGY.md) for local development and production topologies.

| Topology | Control plane | Nodes | Plane↔node transport | Notes |
|----------|---------------|-------|----------------------|-------|
| Local development | One Linux process/host | One or more agents on same or sibling hosts | Authenticated UDS **same-host only**, or mTLS gRPC | UDS never multi-host |
| Production (MVP target) | Single logical plane + PostgreSQL | Multiple Linux execution nodes | Mutually authenticated gRPC for remote | HA plane is post-MVP |
| Same-host prod colocated | Plane + agent on one host | Local agent | Authenticated UDS **or** mTLS gRPC | Still require peer AuthN/AuthZ |

---

## 11. Python / Rust ownership

Normative decision: [ADR-0003](../decisions/ADR-0003-python-rust-boundary.md).

| Concern | Owner |
|---------|-------|
| API, admin HTML, orchestration, DB access, audit assembly, recovery orchestration | Python |
| Signature verification outcome that gates execute, policy enforcement validation, isolation supervision, node protocol enforcement, crypto *usage* via vetted libs, CLI enforcement-adjacent tooling | Rust |
| Durable relational metadata | PostgreSQL |
| Blob bytes | External artifact storage |
| Human IdP / secret backends | External providers |

**All privileged actions terminate in Rust enforcement.** Python may prepare, request, and record—never unilaterally grant execution or perform privileged isolation.

---

## 12. API and IPC boundaries

| Channel | Endpoints | Authentication location | Authorization location | Topology constraint |
|---------|-----------|-------------------------|------------------------|---------------------|
| HTTPS Admin UI / API | Client → Sovereign Control Plane / Admin UI | Control plane session/token validation (TB-01, TB-08); IdP as configured | Control plane RBAC before mutate | Public/operator network |
| SQL | Control plane → PostgreSQL | DB role credentials from external secret handle (TB-03) | Least-privilege DB roles / grants | Private DB network |
| gRPC plane↔node | Control plane client ↔ NEXUS Network Matrix | Mutual TLS identity at connection (TB-04); Rust re-checks peer | Rust Trusted Runtime Authority for execution-affecting RPCs; plane RBAC for who may enqueue | **Remote** multi-host |
| Unix-domain socket | Control plane ↔ local agent | Authenticated UDS peer credentials (TB-04) | Same as gRPC for execution-affecting calls | **Same-host local IPC only**; never multi-host |
| Artifact fetch | Plane/node → Artifact storage | Storage credentials via external secret handles | Storage IAM / signed URLs as configured | Private or authenticated object access |
| Audit export | Sentinel → SIEM/files | Export channel credentials (TB-10) | Plane RBAC for who may export | No secret values in payloads |
| IdP / KMS APIs | Plane/agent → External providers | Provider protocols (OIDC/mTLS/etc.) | Provider policies + plane role mapping | External |

Protocol message schemas and certificate lifecycle UX remain a follow-on ADR but **must not** weaken ADR-0002 transport topology rules.

---

## 13. Storage ownership

| Store | Owner | May contain | Must not contain |
|-------|-------|-------------|------------------|
| PostgreSQL | PostgreSQL (+ plane schema migrations owned by Python) | Identities (non-secret), policies, module metadata, digests, signature metadata, run records, audit events, **secret references/handles only** | Passwords, private keys, session secrets, API tokens, raw key material |
| Artifact storage | External | Module/platform blobs | Signing private keys |
| Host secret material | External IdP/KMS / OS mechanisms | Private keys, tokens | Repository files, fixtures, logs, DB value columns |
| Local node state | Rust agent | Cached policy/artifact digests, run scratch (non-secret) | Self-issued privilege grants |

---

## 14. Security enforcement locations

| Enforcement | Location | Language |
|-------------|----------|----------|
| Human/API authentication & RBAC | Sovereign Control Plane / Admin UI edge | Python (AuthN/AuthZ for *plane* actions only) |
| Secret value exclusion from DB/logs | Schema + writers + export path | Python writers constrained; Rust never receives secrets as “trust substitutes” |
| Plane↔node mutual authentication | NEXUS Network Matrix | Rust node server + plane gRPC client stack |
| Module signature verify-before-execute | Trusted Runtime Authority | **Rust** |
| Policy/authorization validation gating execute | Trusted Runtime Authority | **Rust** |
| Isolation profile allowlist / OCI invoke | Prime Isolation Fabric | **Rust** |
| Execution sequencing & refuse-on-failure | Sovereign Execution Core | **Rust** |
| Workload untrusted posture | TB-06 | Runtime + kernel (**Assumption**) |

Python AuthN/AuthZ protects the control-plane API surface. It is **not** a substitute for Rust execution gates (TB-02).

---

## 15. Risks, assumptions, and cross-document notes

### Assumptions

1. **Assumption:** Host root on execution nodes is honest for MVP (aligned with product charter).  
2. **Assumption:** Operators harden PostgreSQL, PKI, and artifact storage.  
3. **Assumption:** Pinned Podman/crun-class runtime correctly enforces configured rootless profiles.  
4. **Assumption:** Concrete IdP, KMS, policy language, signing algorithms, and distro matrices are selected in later ADRs without weakening this architecture.

### Cross-document tensions (not resolved by rewriting earlier docs)

1. ADR-0001 / charter wording historically emphasized secrets out of plaintext DB *exports*; ADR-0002 / `SR-GEN-010` require **no secret values in database records at all**. This architecture follows ADR-0002 / `SR-GEN-010`.  
2. ADR-0001 listed plane↔node transport as unresolved; ADR-0002 settled topology constraints (remote mTLS gRPC; UDS same-host only). This architecture obeys ADR-0002.  
3. Open PR work on threat-model traceability may refine threat↔requirement links; architecture IDs `TB-01`–`TB-10` remain the binding boundary catalog.

### Known limitations

- No runtime code exists yet; enforcement locations are **planned**.  
- HA control-plane topology is post-MVP.  
- Tamper-proof logging and hardware attestation are **out of scope** until implemented and verified.  
- Frontend JS/TS frameworks are not required and remain out of default scope.

---

## 16. Document control

| Field | Value |
|-------|-------|
| Normative companions | COMPONENT_BOUNDARIES, DATA_FLOWS, DEPLOYMENT_TOPOLOGY, ADR-0003 |
| Trust boundary IDs | Must remain consistent with `docs/security/TRUST_BOUNDARIES.md` (`TB-01`..`TB-10`) |
| Change process | Material ownership or enforcement changes require ADR-0003 (or successor) and security-doc updates |
| Claims rule | Repository inspection overrides aspirational language; absence of code means **planned** |
