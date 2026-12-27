# ADR-0003: Python / Rust Boundary for SOVEREIGN PRIME NEXUS™

- **Status:** Accepted (architecture documentation phase)
- **Date:** 2026-12-27
- **Deciders:** Software architecture / Rust systems / Python platform / security engineering
- **Related:** [REFERENCE_ARCHITECTURE.md](../architecture/REFERENCE_ARCHITECTURE.md), [COMPONENT_BOUNDARIES.md](../architecture/COMPONENT_BOUNDARIES.md), [DATA_FLOWS.md](../architecture/DATA_FLOWS.md), [DEPLOYMENT_TOPOLOGY.md](../architecture/DEPLOYMENT_TOPOLOGY.md), [ADR-0001](./ADR-0001-product-boundary.md), [ADR-0002](./ADR-0002-security-boundaries.md), [TRUST_BOUNDARIES.md](../security/TRUST_BOUNDARIES.md), [SECURITY_REQUIREMENTS.md](../security/SECURITY_REQUIREMENTS.md)

---

## Context

ADR-0001 established that Rust owns trusted runtime enforcement and Python owns the control plane, but left detailed component ownership, API/IPC placement, and enforcement termination points to later architecture work.

ADR-0002 established that:

- The Python control plane is untrusted for enforcement.  
- **Python cannot bypass Rust enforcement.**  
- Remote plane↔node communication uses mutually authenticated gRPC; authenticated Unix-domain sockets are same-host local IPC only.  
- Secret values must not appear in database records.  

The reference architecture introduces thirteen named components. Without a binding ownership ADR, implementers could:

- Place OCI invocation or signature-gate logic in Python  
- Treat plane DB “allow” bits as sufficient for execution  
- Introduce a JS/TS SPA as a required admin frontend  
- Use UDS semantics for multi-host links  
- Split ownership ambiguously across languages  

The repository still has **no runtime enforcement code**. This ADR records the **Python/Rust (and storage/external) ownership boundary** for planned implementation. It does not claim that enforcement ships today.

### Cross-doc tensions (explicit)

1. ADR-0001 unresolved table listed plane↔node transport as open; ADR-0002 settled topology constraints. This ADR **does not reopen** transport product choice beyond those constraints.  
2. Charter/ADR-0001 soft wording on DB secret *exports* vs `SR-GEN-010` / ADR-0002 “no secrets in database records”: this ADR follows **ADR-0002 / SR-GEN-010**. Earlier product docs are not rewritten here.

---

## Decision

### 1. Language and system ownership (normative)

| Component | Primary ownership |
|-----------|-------------------|
| Sovereign Execution Core | Rust |
| Prime Isolation Fabric | Rust |
| NEXUS Network Matrix | Rust (node protocol/enforcement); Python may own only the plane-side client adapter |
| Trusted Runtime Authority | Rust |
| Sovereign Control Plane | Python |
| Prime Orchestration Engine | Python |
| Sentinel Intelligence Layer | Python |
| Continuity and Resilience Fabric | Python |
| Administrative UI | Python |
| PostgreSQL | PostgreSQL |
| Artifact storage | External |
| Execution nodes | Rust |
| External identity and key-management providers | External |

No component may have ambiguous or dual primary ownership. Secondary adapters (for example the Python gRPC client) do not move enforcement authority.

### 2. Privilege termination rule

1. **All privileged actions terminate in Rust enforcement.**  
2. Privileged actions include: isolation start/stop, isolation profile enforcement, cryptographic verification outcomes that gate execute, permission grants affecting node/workload authority, and admission of execution-affecting plane↔node commands after transport AuthN.  
3. Python may authenticate users, authorize *plane API* mutations, persist metadata, orchestrate requests, assemble audit records, and drive recovery *workflows*.  
4. **Python cannot bypass Rust enforcement.** A plane allow, admin override, or database flag is a request or intent—never a unilateral execution grant (TB-02, `SR-GEN-008`).  

### 3. API and IPC boundary

1. Human/admin API and Administrative UI: Python FastAPI; AuthN/AuthZ at the plane edge (TB-01, TB-08).  
2. Remote node channel: mutually authenticated gRPC; AuthN at NEXUS Network Matrix; execution AuthZ in Trusted Runtime Authority.  
3. Authenticated Unix-domain sockets: **same-host local IPC only**; never multi-host.  
4. PostgreSQL: accessed only from the plane with least-privilege roles; credentials from external secret handles.  

### 4. Administrative UI technology

1. Administrative UI is **server-rendered HTML with Python templates**.  
2. The architecture **does not require a frontend framework** (no JavaScript/TypeScript/Node.js SPA or frontend build toolchain as a dependency of the product).  
3. Minimal progressive enhancement is allowed; a SPA requires a future ADR exception.  

### 5. Storage and secrets

1. PostgreSQL owns durable relational metadata; Python owns schema migrations.  
2. Artifact storage is external; trust requires Rust digest+signature verification before execute.  
3. **Never place secrets in source code, manifests, logs, test fixtures, or database records.**  

### 6. Honesty and implementation status

1. Capabilities described in architecture docs are **planned** until code and tests exist.  
2. Do not claim hardware-backed attestation or tamper-proof logging without implementation and verification.  

---

## Consequences

### Positive

- Unambiguous ownership for all thirteen components  
- Clear termination of privileged actions in Rust  
- Prevents SPA/frontend-framework scope creep by default  
- Aligns API/IPC AuthN/AuthZ locations with TB-01..TB-10  

### Negative / costs

- Node agents must carry real validation logic (cannot be thin remote shells)  
- Plane features that “feel like” enforcement still require duplicated validation on Rust  
- Developers must run Rust toolchains for node-side work even when iterating on Python UX  

### Neutral

- Exact gRPC schemas, crypto library crates, and IdP products remain later ADRs  
- HA plane topology remains post-MVP per ADR-0001  

---

## Alternatives considered

| Alternative | Why rejected |
|-------------|--------------|
| Python invokes Podman/crun directly | Privileged isolation from Python; violates `SR-GEN-006` |
| Plane DB allow bit sufficient to execute | Python would bypass Rust; violates `SR-GEN-008` / TB-02 |
| Shared “either language” ownership for Network Matrix | Ambiguous ownership; blurs AuthZ termination |
| Require React/Vue/Next admin SPA | Conflicts with ADR-0001 and `SR-CP-002`; unnecessary for MVP |
| UDS across hosts via SSH tunnel “as local” | Violates TB-04 / ADR-0002 same-host-only rule |
| Store encrypted secrets in PostgreSQL rows | Still places secrets in database records; violates `SR-GEN-010` |

---

## Compliance with repository state

| Item | State |
|------|-------|
| Architecture docs + this ADR | Present after this change |
| Automated architecture consistency tests | Present after this change |
| Runtime Python/Rust enforcement code | **Not present** (planned) |

---

## Follow-on ADRs still required

Constrained by this boundary and by ADR-0002:

| Topic | Notes |
|-------|-------|
| Plane↔node message schema & cert lifecycle | Must obey mTLS remote / UDS same-host |
| Module signing scheme & key hierarchy | Non-custom crypto; verified in Rust |
| Policy language / evaluation model | Authored in plane; **validated in Rust** |
| Human & service identity (IdP/MFA) | External providers |
| Secret management backend | External; no secret values in DB records |
| Linux distro & OCI runtime matrix | Pin proven versions |
| Audit event schema & retention | Durable; not tamper-proof until WORM exists |
| Module blob storage product choice | External artifact storage |
| Control-plane HA | Post-MVP |
| Frontend SPA exception | Only if proven necessary |

---

## Document control

Supersession: A future ADR may refine mechanisms but must not weaken Decision §§1–5 without explicit security review and updates to the threat model and trust boundaries.
