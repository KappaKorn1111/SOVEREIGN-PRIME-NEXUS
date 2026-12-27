# ADR-0002: Security Boundaries for SOVEREIGN PRIME NEXUS™

- **Status:** Accepted (security documentation phase)
- **Date:** 2026-12-27
- **Deciders:** Security engineering / platform architecture (initial security boundary set)
- **Related:** [THREAT_MODEL.md](../security/THREAT_MODEL.md), [SECURITY_REQUIREMENTS.md](../security/SECURITY_REQUIREMENTS.md), [TRUST_BOUNDARIES.md](../security/TRUST_BOUNDARIES.md), [ADR-0001](./ADR-0001-product-boundary.md), [PRODUCT_CHARTER.md](../product/PRODUCT_CHARTER.md)

---

## Context

ADR-0001 established the product boundary (Linux-first, self-hosted, Python control plane, Rust node agents, PostgreSQL, signed modules, rootless OCI, honest security claims) but left multiple security-affecting decisions unresolved under placeholder “ADR-0002+” rows (transport, signing, identity, secrets, policy language, and more).

Implementation must not invent privilege relationships that violate the standing engineering contract:

- Deny by default; fail closed; least privilege  
- No execute-before-verify  
- No agent self-grant  
- No privileged operations from Python  
- Rust independently validates security-critical enforcement  
- No custom cryptography  
- No secrets in source, manifests, logs, fixtures, or **database records**  
- No attestation / tamper-proof logging claims without implementation  

The repository still has **no runtime enforcement code**. This ADR records **security boundary decisions** that subsequent design and code must obey, without pretending those controls already ship.

ADR-0001’s unresolved table listed several topics as “ADR-0002+”. **This ADR settles the security-boundary subset** (enforcement authority, secret storage, transport *topology constraints*, isolation authority, documentation honesty). It does **not** fully specify crypto algorithms, IdP products, policy language syntax, or distro matrices—those remain later ADRs, constrained by this boundary.

### Cross-doc tension called out

Product charter / ADR-0001 wording emphasizes keeping secrets out of plaintext database *exports* and logged values. The standing contract is stricter: **secret values must not be stored in database records at all**. This ADR adopts the standing contract. Charter text was not rewritten here to avoid scope creep; authors must follow this ADR and `SECURITY_REQUIREMENTS.md` for implementation.

---

## Decision

### 1. Enforcement authority (normative)

1. The **Rust node agent** (and related Rust enforcement tooling) is the **authoritative enforcement path** for: module signature verification outcomes that gate execution, authorization/policy validation that gates execution, isolation profile validation, and refusal to start OCI workloads on failure.  
2. The **Python control plane is untrusted for enforcement**. It may authenticate users, store metadata, and emit run *requests* / intended decisions.  
3. **Python cannot bypass Rust enforcement.** A plane-side allow, DB flag, or admin override that is not independently validated by Rust **must not** result in workload start.  
4. **Fail closed** and **deny by default** apply to all security gates above.

### 2. Privilege and self-grant

1. No privileged isolation or host security mutation is performed from Python directly.  
2. No node agent may grant itself permissions; grants originate from externally authoritative, verified policy/identity material.  
3. Production builds must not ship skip-verify or skip-policy switches.

### 3. Cryptography and modules

1. Cryptography uses vetted libraries / platform facilities only—**never custom cryptography**.  
2. Modules require signature verification bound to canonical artifact digests before execution (**module-signing** gate).  
3. Unsigned or mismatched artifacts are refused before OCI invocation.

### 4. Isolation boundary

1. Workload isolation uses a proven **rootless OCI** runtime (Podman/crun class or ADR-approved equivalent)—**not** a custom sandbox.  
2. Isolation profiles are allowlisted; privileged and host-namespace sharing are denied by default.  
3. **Isolation-escape** is treated as a Critical threat class with planned controls and residual kernel/runtime risk disclosed as assumptions—not “solved by marketing.”

### 5. Transport topology constraints

Without selecting every wire detail of the future protocol ADR, these constraints are binding:

1. **Remote** plane↔node communication: **mutually authenticated gRPC** with Protocol Buffers.  
2. **Authenticated Unix-domain sockets**: **same-host local IPC only**.  
3. Misconfigured remote use of local-only IPC assumptions must **fail closed**.

Exact message schemas, certificate lifecycle UX, and dual-mode discovery remain a dedicated follow-on ADR, but may not weaken these constraints.

### 6. Secrets and evidence honesty

1. **Never place secrets in source code, manifests, logs, test fixtures, or database records.** Database columns may hold references/handles only.  
2. Do not claim **hardware-backed attestation** unless implemented and verified in-repo.  
3. Do not claim **tamper-proof logging** unless external immutable storage is implemented and verified. MVP audit is durable and inspectable only.

### 7. Documentation and verification discipline

1. Threats are analyzed with **STRIDE + abuse cases** in `docs/security/THREAT_MODEL.md`.  
2. Every threat record includes the twelve required fields; every Critical threat maps to a planned control and planned test.  
3. Unverified conditions are labeled **Assumption**.  
4. Repository documentation tests enforce structural and contract-critical assertions for these security docs.

---

## Consequences

### Positive

- Clear authority split prevents “Python said allow” execution bypasses  
- Transport topology cannot silently drop mutual auth for remote nodes  
- Stricter secret-storage rule reduces credential sprawl in PostgreSQL  
- Honest residual risk language blocks false assurance  

### Negative / costs

- Node agents must carry policy/signature validation logic (cannot be thin SSH wrappers)  
- Some charter wording remains slightly softer on DB secrets until a future erratum  
- Follow-on ADRs still required for algorithms, IdP, policy language, and distro/runtime pins  

### Neutral

- Choice of specific vetted crypto library stack deferred  
- HA control-plane topology remains post-MVP per ADR-0001  

---

## Alternatives considered

| Alternative | Why rejected |
|-------------|--------------|
| Treat control-plane DB allow bit as sufficient for execution | Violates Python-cannot-bypass-Rust; collapses enforcement |
| Python calls Podman directly for isolation | Privileged/enforcement ops from Python; forbidden |
| Custom in-process sandbox | Rejected by product boundary; higher risk |
| UDS for remote nodes via SSH tunnel “as if local” without mTLS design | Blurs TB-04; remote must be mutually authenticated gRPC |
| Store private keys encrypted in PostgreSQL rows | Still places secrets in database records; violates standing contract; prefer external secret systems |
| Claim tamper-proof audit using only PostgreSQL | Honesty violation; WORM not implemented |

---

## Compliance with repository state

At acceptance of this ADR:

| Item | State |
|------|-------|
| Security docs (`docs/security/*`, this ADR) | Present after this change |
| Automated tests for security doc contracts | Present after this change |
| Runtime enforcement, signing pipeline, mTLS, OCI integration | **Not present** (planned) |

Capabilities remain **planned** until code and tests prove otherwise.

---

## Follow-on ADRs still required

These remain unresolved and must not contradict this boundary ADR:

| Topic | Notes |
|-------|-------|
| Plane↔node message schema & cert lifecycle | Must obey mutual gRPC remote / UDS same-host rules |
| Module signing scheme & key hierarchy | Non-custom crypto; revocation |
| Policy language / evaluation model | Authored in plane; **validated in Rust** |
| Human & service identity (IdP/MFA) | Least privilege roles |
| Secret management backend | External; no secret values in DB records |
| Linux distro & OCI runtime matrix | Pin proven versions |
| Audit event schema & retention | Durable; not tamper-proof until WORM exists |
| Module blob storage | References vs object store |
| Control-plane HA | Post-MVP |
| Frontend SPA exception | Default remains server-rendered HTML |

---

## Document control

Supersession: A future ADR may refine mechanisms but must not weaken Decision §§1–6 without explicit security review and threat-model updates.
