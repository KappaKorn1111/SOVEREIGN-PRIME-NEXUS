# ADR-0001: Product Boundary for SOVEREIGN PRIME NEXUS™

- **Status:** Accepted (charter phase)
- **Date:** 2026-12-27
- **Deciders:** Product architecture / platform engineering (initial charter)
- **Related:** [PRODUCT_CHARTER.md](../product/PRODUCT_CHARTER.md), [MVP_SCOPE.md](../product/MVP_SCOPE.md), [GLOSSARY.md](../product/GLOSSARY.md)

---

## Context

The repository `KappaKorn1111/SOVEREIGN-PRIME-NEXUS` is at bootstrap: aside from a minimal `README.md`, no control plane, node agent, database schema, isolation integration, admin UI, signing pipeline, or CI existed at charter adoption. The organization needs an authoritative product boundary so subsequent implementation prompts do not invent scope, claim unimplemented security properties, or blur Python/Rust responsibilities.

Without a written boundary, teams risk:

- Treating planned capabilities as shipped features
- Implementing privileged enforcement in Python
- Inventing custom sandboxes or cryptography
- Expanding into SaaS multi-tenant or non-Linux hosts before the Linux self-hosted MVP exists

## Decision

1. **SOVEREIGN PRIME NEXUS™** is defined as a **Linux-first, self-hosted** platform with:
   - One **Python FastAPI control plane** (API + server-rendered admin UI)
   - **Multiple Rust-managed execution nodes**
   - **PostgreSQL** for durable metadata
   - **Signed modules** and **verify-before-execute**
   - **Policy-governed execution** with **Rust-validated enforcement**
   - **Rootless OCI isolation** via a proven runtime (Podman/crun class)—**not** a custom sandbox
   - **Audit logging** (durable; not claimed tamper-proof in MVP)
   - **Recovery workflows** for common operational failures

2. **Language boundary**
   - **Rust:** trusted runtime enforcement, node agents, isolation supervision, cryptography *usage* (vetted libraries only), policy enforcement validation, CLI tooling, performance-critical components.
   - **Python:** control plane, API services, orchestration, administrative workflows, database access, reporting, automation.
   - **JavaScript/TypeScript/Node.js/frontend build frameworks** are **out of default scope** unless a later ADR proves necessity. Prefer server-rendered HTML with Python templates and minimal progressive enhancement.

3. **Security non-negotiables** (product law)
   - Deny by default; fail closed; least privilege
   - No module executes before verification and authorization
   - No agent may grant itself permissions
   - No privileged operation from Python directly
   - Security-critical enforcement independently validated by Rust
   - Never implement custom cryptography
   - Never place secrets in source, manifests, logs, fixtures, or plaintext DB exports
   - Do not claim hardware-backed attestation or tamper-proof logging unless implemented and verified

4. **Honesty rule for documentation and releases**  
   Capabilities are described as **planned**, **in progress**, or **implemented** based on repository evidence. Marketing language must not override inspection.

5. **Normative document set**  
   Product meaning is defined by the charter trio plus this ADR. MVP vs non-MVP splits in [MVP_SCOPE.md](../product/MVP_SCOPE.md) are binding for milestone declarations.

## Consequences

### Positive

- Clear MVP target for implementation sequencing
- Explicit Python/Rust privilege split reduces accidental insecure designs
- Deferred advanced trust claims (attestation, WORM logs) avoid false assurance
- Unresolved technical choices are listed for follow-on ADRs instead of being silently assumed

### Negative / costs

- First release excludes non-Linux nodes and SaaS multi-tenant hosting
- Operators must supply Linux hosts with a supported rootless OCI runtime
- Protocol, policy language, identity, and signing details remain unresolved until later ADRs—implementation of those areas must not invent permanent contracts without ADRs

### Neutral

- Choice between gRPC and authenticated Unix-domain sockets (or both) is deferred
- Distro support matrix is deferred

## Alternatives considered

| Alternative | Why rejected |
|-------------|--------------|
| Python-only agent with privileged isolation | Violates “no privileged ops from Python” and weakens enforcement independence |
| Custom in-process sandbox | Higher risk and maintenance; contradicts “use proven OCI runtime” |
| Claim attestation / tamper-proof logs at charter time | Unverified claims; forbidden by security honesty rules |
| JS/TS SPA as default admin UI | Unnecessary for MVP; conflicts with server-rendered preference unless ADR justifies |
| Cloud multi-tenant SaaS as first target | Expands threat model and ops surface before self-hosted Linux MVP exists |
| Document features as already built | False; repository has no runtime yet |

## Unresolved decisions (require later ADRs)

The following are **explicitly not decided** by ADR-0001. Implementation that permanently binds the project should land a dedicated ADR first.

| Tentative ID | Decision needed | Notes |
|--------------|-----------------|-------|
| ADR-0002+ | Plane↔node transport | gRPC + protobuf vs authenticated UDS vs dual support |
| ADR-0002+ | Module signing scheme & key hierarchy | Non-custom crypto only; key custody model |
| ADR-0002+ | Policy language / evaluation model | Where policies are authored vs where Rust validates |
| ADR-0002+ | Human & service identity | AuthN/AuthZ for admin UI, APIs, publishers, nodes |
| ADR-0002+ | Secret management backend | OS keyring, Vault-class, cloud KMS, etc. |
| ADR-0002+ | Linux distro & OCI runtime matrix | Exact Podman/crun versions and tested distros |
| ADR-0002+ | Audit event schema & retention | Fields, PII rules, export formats |
| ADR-0002+ | Module blob storage | DB-only references vs object store |
| ADR-0002+ | Control-plane HA topology | Post-MVP production detail |
| ADR-0002+ | Frontend exception policy | Only if SPA/JS framework becomes necessary |

## Compliance with repository state

At acceptance of this ADR:

- **Implemented:** product documentation defining the boundary (this ADR and companions).
- **Not implemented:** all runtime MVP components listed in [MVP_SCOPE.md](../product/MVP_SCOPE.md).

Future ADRs must update status fields and must not redefine MVP completeness without revising `MVP_SCOPE.md`.
