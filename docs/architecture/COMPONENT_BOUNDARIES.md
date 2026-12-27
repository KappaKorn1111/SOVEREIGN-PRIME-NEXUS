# SOVEREIGN PRIME NEXUS™ — Component Boundaries

**Status:** Normative component boundary definition (documentation phase)  
**Companions:** [REFERENCE_ARCHITECTURE.md](./REFERENCE_ARCHITECTURE.md), [DATA_FLOWS.md](./DATA_FLOWS.md), [DEPLOYMENT_TOPOLOGY.md](./DEPLOYMENT_TOPOLOGY.md), [ADR-0003](../decisions/ADR-0003-python-rust-boundary.md), [TRUST_BOUNDARIES.md](../security/TRUST_BOUNDARIES.md)  
**Repository status:** Boundaries describe the **intended** system. Components are **not implemented** yet. This document does not claim shipped enforcement.

---

## 1. Purpose

Eliminate ambiguous ownership. For each of the thirteen components, define:

- Primary ownership (exactly one)  
- Responsibilities  
- Interfaces (inbound / outbound)  
- Non-responsibilities (explicit exclusions)  
- Security enforcement role  
- Failure behavior summary  

---

## 2. Ownership legend

| Primary ownership label | Meaning |
|-------------------------|---------|
| **Rust** | Implemented and enforced in Rust components; privileged/enforcement authority |
| **Python** | Implemented in the Python control-plane process tree; **untrusted for execution enforcement** |
| **PostgreSQL** | Database engine and durable relational storage |
| **External** | Operator-provided system outside the application binary set |

No component may list ownership as “TBD”, “shared without primary”, or “either language”.

---

## 3. Component definitions

### 3.1 Sovereign Execution Core

| Field | Value |
|-------|-------|
| **Primary ownership** | Rust |
| **Runs on** | Execution nodes |
| **Trust domain** | TD-NODE-AGENT |
| **Related boundaries** | TB-02, TB-05 |

**Responsibilities**

- Sequence verify-before-execute on the node.  
- Own node-local run lifecycle states through terminal success/failure/deny.  
- Refuse execution when Trusted Runtime Authority gates fail.  
- Report outcomes to the plane via NEXUS Network Matrix.  

**Interfaces**

- Inbound: authorized execute directives from Trusted Runtime Authority; plane run requests only after Network Matrix AuthN/AuthZ.  
- Outbound: start/stop/supervise requests to Prime Isolation Fabric; status events to Network Matrix.  

**Non-responsibilities**

- Must not grant itself permissions.  
- Must not implement a custom sandbox.  
- Must not accept plane “allow” as sufficient without TRA validation.  
- Must not store secret values in local state beyond OS-managed credential handles.  

**Privileged actions:** All execution-start decisions terminate here only after Rust TRA validation—**Rust enforcement**.

**Failure behavior:** Fail closed on any gate or supervisor error; crash → in-flight runs terminal-fail; recovery via Continuity Fabric + re-enroll—never skip verify.

---

### 3.2 Prime Isolation Fabric

| Field | Value |
|-------|-------|
| **Primary ownership** | Rust |
| **Runs on** | Execution nodes |
| **Trust domain** | TD-NODE-AGENT / TD-OCI-RUNTIME |
| **Related boundaries** | TB-05, TB-06 |

**Responsibilities**

- Supervise workloads using a proven rootless OCI runtime (Podman/crun class or ADR-approved equivalent).  
- Enforce allowlisted isolation profiles; deny privileged/host-namespace flags by default (`SR-NA-004`, `SR-IB-*`).  
- Start OCI only after Sovereign Execution Core / TRA authorize.  

**Interfaces**

- Inbound: validated start requests from Sovereign Execution Core.  
- Outbound: OCI runtime API/CLI (allowlisted path); cgroup/process observation.  

**Non-responsibilities**

- Must not invent a custom container/sandbox runtime.  
- Must not be invokable from Python.  
- Must not weaken profiles because the plane requested it without TRA allowlist validation.  

**Privileged actions:** Isolation start/stop and profile enforcement terminate in **Rust**.

**Failure behavior:** Missing runtime, disallowed profile, or supervisor error → refuse start (fail closed); escape treated as Critical residual risk under OCI/kernel assumptions (TM-IB-001).

---

### 3.3 NEXUS Network Matrix

| Field | Value |
|-------|-------|
| **Primary ownership** | Rust |
| **Secondary adapter** | Python (control-plane gRPC/UDS client only) |
| **Runs on** | Node server (Rust authoritative); plane client adapter (Python) |
| **Related boundaries** | TB-04 |

**Responsibilities**

- Provide the plane↔node channel.  
- **Remote:** mutually authenticated gRPC with Protocol Buffers (`SR-NW-001`).  
- **Local:** authenticated Unix-domain sockets for **same-host local IPC only**—never multi-host (`SR-NW-002`).  
- Fail closed on authentication or integrity failure (`SR-NW-003`).  
- Deliver run requests as *requests*, not grants.  

**Interfaces**

- Inbound (node): mTLS gRPC or authenticated UDS from plane.  
- Outbound (node): messages into Trusted Runtime Authority / Execution Core.  
- Plane client: Python stubs call the same protocol under plane process ownership of the *client*, not of enforcement.  

**Non-responsibilities**

- Must not treat UDS as a remote trust mechanism.  
- Must not authorize execution (that is TRA).  
- Must not expose unauthenticated transports in production profiles.  

**Authentication location:** Mutual TLS (remote) or authenticated UDS peer check (same-host) at connection accept.  
**Authorization location:** Execution-affecting RPCs authorized by Trusted Runtime Authority after connection AuthN; plane RBAC decides who may enqueue requests.

**Failure behavior:** Auth failure → drop; partition → no speculative execute; mislabeled remote-as-local → fail closed.

---

### 3.4 Trusted Runtime Authority

| Field | Value |
|-------|-------|
| **Primary ownership** | Rust |
| **Runs on** | Execution nodes (and related Rust enforcement tooling) |
| **Related boundaries** | TB-02, TB-05, TB-07 |

**Responsibilities**

- Independently validate module signatures (vetted crypto libraries only).  
- Independently validate authorization/policy even if the plane sent allow (`SR-NA-002`, `SR-GEN-008`).  
- Validate isolation profile against allowlists before Execution Core proceeds.  
- Produce deny decisions that are authoritative for execution truth.  

**Interfaces**

- Inbound: run requests from Network Matrix; policy/signature material (digests, metadata—not secret keys).  
- Outbound: allow/deny to Sovereign Execution Core; auditable decision records toward plane.  

**Non-responsibilities**

- Must not implement custom cryptography.  
- Must not trust Python as enforcement authority.  
- Must not ship production skip-verify / skip-policy switches (`SR-NA-008`).  

**Privileged actions:** Signature and policy outcomes that gate execute terminate in **Rust**.

**Failure behavior:** Any validation error → deny (fail closed); stale/missing policy material → deny.

---

### 3.5 Sovereign Control Plane

| Field | Value |
|-------|-------|
| **Primary ownership** | Python |
| **Tech (planned)** | FastAPI |
| **Related boundaries** | TB-01, TB-02, TB-03, TB-08 |

**Responsibilities**

- Authenticated HTTP(S) APIs for platform management.  
- Persist and query durable metadata via PostgreSQL.  
- Emit orchestration intents and node requests.  
- Host Administrative UI routes.  
- Treat node enforcement results as authoritative for execution truth (`SR-CP-003`).  

**Interfaces**

- Inbound: HTTPS clients (Admin UI / API).  
- Outbound: PostgreSQL; artifact storage references; Network Matrix client; IdP/KMS reference APIs; Orchestration / Sentinel / Continuity modules.  

**Non-responsibilities**

- Must not invoke OCI runtimes.  
- Must not perform signature verification that alone authorizes execution.  
- Must not flip host isolation knobs (`SR-CP-007`).  
- **Python cannot bypass Rust enforcement.**  

**Failure behavior:** AuthN/AuthZ failure → deny mutate; DB required-write failure → fail closed for those operations; never emit “offline grants”.

---

### 3.6 Prime Orchestration Engine

| Field | Value |
|-------|-------|
| **Primary ownership** | Python |
| **Related boundaries** | TB-02 |

**Responsibilities**

- Select eligible nodes and record run intents.  
- Drive plane-side run state machines (pending, requested, terminal).  
- Coordinate with Continuity Fabric for interrupted-run handling.  

**Interfaces**

- Inbound: Control Plane API / Admin actions.  
- Outbound: PostgreSQL run records; Network Matrix run requests.  

**Non-responsibilities**

- Must not authorize execution on the node.  
- Must not bypass TRA by writing an “executed” state without node evidence.  

**Failure behavior:** On node deny/partition, mark intents denied/failed per policy; no retry that skips gates.

---

### 3.7 Sentinel Intelligence Layer

| Field | Value |
|-------|-------|
| **Primary ownership** | Python |
| **Related boundaries** | TB-10 |

**Responsibilities**

- Assemble structured audit events for security-relevant actions.  
- Provide operator investigation queries and export interfaces.  
- Ensure audit payloads contain **no secret values** (`SR-LE-004`).  

**Interfaces**

- Inbound: plane events; node-reported outcomes.  
- Outbound: PostgreSQL audit storage; optional SIEM/file export (TB-10).  

**Non-responsibilities**

- Must not claim tamper-proof / WORM logging unless external immutable storage is implemented and verified (`SR-GEN-012`).  
- Must not grant DELETE on audit to ordinary DB roles (`SR-LE-002`).  

**Failure behavior:** If durable audit write required for a security action fails, fail closed for that action per policy; exports omit secrets.

---

### 3.8 Continuity and Resilience Fabric

| Field | Value |
|-------|-------|
| **Primary ownership** | Python |
| **Related boundaries** | TB-04, TB-08, EP-09 |

**Responsibilities**

- Orchestrate recovery workflows: control-plane restart safety, node reconnect/re-enroll, interrupted-run terminalization.  
- Document and mechanically support operator recovery steps (planned runbooks + APIs).  

**Interfaces**

- Inbound: operator recovery actions; health signals.  
- Outbound: Control Plane / Orchestration state updates; Network Matrix re-enroll requests (still subject to Rust identity rules).  

**Non-responsibilities**

- Must not mint node privileges.  
- Must not disable signature/policy gates as “break-glass” without audited elevated path that still cannot skip Rust verify (`SR-IN-002`).  

**Failure behavior:** Recovery always re-establishes AuthN; replay of interrupted runs requires re-authorization (threat posture aligned with recovery threats in the threat model).

---

### 3.9 Administrative UI

| Field | Value |
|-------|-------|
| **Primary ownership** | Python |
| **Tech (planned)** | Server-rendered HTML with Python templates |
| **Related boundaries** | TB-01, TB-08 |

**Responsibilities**

- Operator administration: nodes, modules, policies, runs, audit views.  
- Use server-rendered HTML; progressive enhancement only as needed.  

**Interfaces**

- Inbound: browser HTTPS.  
- Outbound: Control Plane application services (same process or internal API).  

**Non-responsibilities**

- Must not require a JavaScript/TypeScript/Node.js frontend build framework.  
- Must not embed a SPA unless a later ADR proves necessity (`SR-CP-002`).  
- Must not perform privileged enforcement in the browser or in Python templates.  

**Authentication location:** Control plane session/IdP integration at UI/API edge.  
**Authorization location:** Control plane RBAC.  

**Failure behavior:** Unauthenticated users denied; CSRF/session failures deny mutate.

---

### 3.10 PostgreSQL

| Field | Value |
|-------|-------|
| **Primary ownership** | PostgreSQL |
| **Schema migrations owner** | Python (control plane) |
| **Related boundaries** | TB-03 |

**Responsibilities**

- Durable storage for identities (non-secret), policies, module registry metadata, digests, signature metadata, run records, audit events.  
- Enforce least-privilege roles for plane access.  

**Interfaces**

- Inbound: SQL from Sovereign Control Plane with DB credentials sourced from external secret handles.  

**Non-responsibilities**

- Must not store secret **values** in database records (`SR-GEN-010`, TB-03)—references/handles only.  
- Must not be reachable from workloads or untrusted networks by default.  

**Authentication location:** PostgreSQL auth (password/cert/IAM) using secrets from external KMS—not from repo or DB plaintext dumps.  
**Authorization location:** DB roles/grants.  

**Failure behavior:** Unavailability → plane fails closed for durable security writes; restore via operator backups (`SR-DL-001`).

---

### 3.11 Artifact storage

| Field | Value |
|-------|-------|
| **Primary ownership** | External |
| **Related boundaries** | TB-07, TB-09 |

**Responsibilities**

- Store content-addressed module and platform blobs.  
- Provide authenticated fetch for plane and nodes.  

**Interfaces**

- Inbound: publish from authorized publishers via plane; CI release uploads (planned).  
- Outbound: blob bytes to verifiers; plane stores references in PostgreSQL.  

**Non-responsibilities**

- Must not store publisher private keys.  
- Must not be treated as trusted without digest+signature verification in Rust.  

**Authentication location:** Object-store credentials / signed URLs from external secret handles.  
**Authorization location:** Storage IAM plus plane publish RBAC (TB-07).  

**Failure behavior:** Missing or mismatched digest → Rust deny execute; storage outage → deny runs needing fetch.

---

### 3.12 Execution nodes

| Field | Value |
|-------|-------|
| **Primary ownership** | Rust |
| **Host OS** | Linux x86_64 (first release) |
| **Related boundaries** | TB-04, TB-05, TB-06 |

**Responsibilities**

- Provide the host environment for the Rust node agent stack (Execution Core, TRA, Isolation Fabric, Network Matrix server) and allowlisted rootless OCI runtime.  
- Maintain node identity credentials outside database value columns.  

**Interfaces**

- Inbound: plane channel (gRPC or same-host UDS).  
- Outbound: OCI runtime; optional artifact fetches; status to plane.  

**Non-responsibilities**

- Non-Linux nodes out of first release.  
- Must not self-enroll with elevated privileges.  

**Failure behavior:** Agent/host crash → fail closed; re-enroll required after identity loss; hostile root out of MVP software control (**Assumption**).

---

### 3.13 External identity and key-management providers

| Field | Value |
|-------|-------|
| **Primary ownership** | External |
| **Related boundaries** | TB-08, TB-04 (credential issuance), SR-ID-* |

**Responsibilities**

- Authenticate humans and services (IdP).  
- Hold secret/key material (KMS/secret manager/OS keystore).  
- Issue references/handles consumable by plane and agents.  

**Interfaces**

- Inbound: login/federation; secret read APIs.  
- Outbound: identity assertions; secret handles—not values into PostgreSQL.  

**Non-responsibilities**

- Concrete vendor/product selection is a later ADR; providers must satisfy `SR-ID-001`..`SR-ID-004` and `SR-GEN-010`.  
- Must not be replaced by storing raw secrets in DB records.  

**Authentication location:** Provider protocols (e.g., OIDC, mTLS client certs).  
**Authorization location:** Provider policies + plane role mapping.  

**Failure behavior:** IdP/KMS outage → deny authentication and operations requiring secrets; fail closed.

---

## 4. Boundary diagram

```mermaid
flowchart LR
  subgraph PythonOwned["Primary ownership: Python"]
    CP[Sovereign Control Plane]
    Orch[Prime Orchestration Engine]
    Sent[Sentinel Intelligence Layer]
    Cont[Continuity and Resilience Fabric]
    UI[Administrative UI]
  end

  subgraph RustOwned["Primary ownership: Rust"]
    Net[NEXUS Network Matrix]
    TRA[Trusted Runtime Authority]
    SEC[Sovereign Execution Core]
    PIF[Prime Isolation Fabric]
    Node[Execution nodes]
  end

  subgraph DataOwned["Primary ownership: PostgreSQL / External"]
    PG[(PostgreSQL)]
    Art[Artifact storage]
    IdP[External identity and key-management providers]
  end

  UI --> CP
  CP --> Orch
  CP --> Sent
  CP --> Cont
  CP --> PG
  CP --> Art
  CP --> IdP
  CP -->|requests TB-02| Net
  Net --> TRA
  TRA --> SEC
  SEC --> PIF
  Node --- Net
  Node --- TRA
  Node --- SEC
  Node --- PIF
```

---

## 5. Privileged action → Rust termination map

| Privileged action | May be requested by | Must terminate in |
|-------------------|---------------------|-------------------|
| Module signature verification outcome gating execute | Plane / publisher metadata | Trusted Runtime Authority (Rust) |
| Policy/authorization decision gating execute | Orchestration intent | Trusted Runtime Authority (Rust) |
| Isolation profile validation | Plane requested profile | Trusted Runtime Authority + Prime Isolation Fabric (Rust) |
| OCI workload start/stop | Execution Core | Prime Isolation Fabric (Rust) |
| Node permission grants | Continuity / Admin | External identity + verified policy material validated by Rust—**never** agent self-grant |
| Plane↔node admission | Plane client | NEXUS Network Matrix AuthN + TRA AuthZ (Rust) |

**All privileged actions terminate in Rust enforcement.** **Python cannot bypass Rust enforcement.** Plane allows are requests only.

---

## 6. Document control

Changes that move a component’s primary ownership or allow Python to perform privileged isolation require an ADR superseding ADR-0003 and updates to the threat model and trust boundaries.
