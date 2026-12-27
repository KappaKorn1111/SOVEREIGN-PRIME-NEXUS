# SOVEREIGN PRIME NEXUS™ — Trust Boundaries

**Status:** Normative trust-boundary definition (documentation phase)  
**Companions:** [THREAT_MODEL.md](./THREAT_MODEL.md), [SECURITY_REQUIREMENTS.md](./SECURITY_REQUIREMENTS.md), [ADR-0002](../decisions/ADR-0002-security-boundaries.md)  
**Repository status:** Boundaries below describe the **intended** architecture. Components are **not implemented** yet unless repository evidence shows otherwise. Enforcement at each boundary is **Planned**, not shipped. This document does not claim shipped enforcement.

---

## 1. Purpose

Define where trust begins and ends, what may cross each boundary, and which side is authoritative for security decisions.

---

## 2. Trust domains

| Domain ID | Domain | Trust posture |
|-----------|--------|---------------|
| TD-UNTRUSTED-NET | External networks and browsers | Untrusted |
| TD-ADMIN-USER | Human operators/admins with valid credentials | Partially trusted (insider risk remains) |
| TD-PUBLISHER | Module publishers with signing capability | Partially trusted for content benevolence; crypto authenticity only if keys safe |
| TD-CONTROL-PLANE | Python FastAPI control plane | **Trusted for orchestration metadata; untrusted for enforcement** |
| TD-POSTGRES | PostgreSQL metadata store | Trusted for durability if operator-hardened; **must not hold secret values** |
| TD-NODE-AGENT | Rust node agent | **Trusted enforcement core on the node** (subject to host integrity) |
| TD-OCI-RUNTIME | Podman/crun class runtime | Trusted isolation mechanism under **Assumption** of correct enforcement |
| TD-WORKLOAD | Running module container | Untrusted |
| TD-HOST-OS | Node/control-plane host operating system | Trusted admin realm for MVP (**Assumption:** honest root) |
| TD-CI-RELEASE | Build and signing pipeline | Trusted when keys and runners are protected (**Assumption**) |

---

## 3. Boundary catalog

### TB-01 — Untrusted network → Control plane

- **Crossing:** HTTPS clients → FastAPI API / Admin UI  
- **Must enforce (Planned):** Authentication, authorization, deny by default, TLS in production profiles, rate limits  
- **Must not trust:** Client-supplied role claims without verification; client assertions that a module “is safe”  
- **Entry points:** EP-01, EP-02  
- **Related threats:** TM-CP-002, TM-ID-002, TM-NW-002, TM-DS-001  

### TB-02 — Control plane (Python) → Rust enforcement

- **Crossing:** Orchestration intents / run requests from plane toward node agent  
- **Authoritative side for execution:** **Rust node agent** (Planned)  
- **Normative rule:** **Python cannot bypass Rust enforcement.** Plane “allow” is a request, never a unilateral grant.  
- **Must re-validate on Rust side (Planned):** Module signature, authorization/policy, isolation profile, identity of requester as applicable  
- **Related threats:** TM-CP-001, TM-NA-002, TM-CP-004, TM-NA-005  

### TB-03 — Control plane → PostgreSQL

- **Crossing:** SQL via least-privilege DB roles (Planned schema/roles)  
- **May store:** Identities (non-secret), policy documents, module registry metadata, digests, signature *metadata*, run records, audit events, **secret references/handles only**  
- **Must not store:** Raw passwords, private keys, session secrets, API tokens, or other secret **values** in database records (standing contract / SR-GEN-010)  
- **Related threats:** TM-DL-001, TM-LE-001, TM-LE-002, TM-MS-003, TM-ID-001  

### TB-04 — Plane ↔ Node agent channel

- **Remote (Planned):** Mutually authenticated gRPC (Protocol Buffers)  
- **Local same-host only (Planned):** Authenticated Unix-domain sockets  
- **Forbidden:** Using UDS semantics or unauthenticated transports as a substitute for remote mutual auth  
- **Fail closed** on authentication or integrity failure  
- **Related threats:** TM-NW-001, TM-ID-001, TM-ID-004, TM-UR-003  

### TB-05 — Node agent → OCI runtime / workload start

- **Crossing:** Agent invokes runtime only after verify-before-execute succeeds (Planned)  
- **Must enforce (Planned):** Allowlisted rootless profiles; no privileged flags; runtime path allowlist  
- **Related threats:** TM-NA-001, TM-NA-004, TM-MS-001, TM-IB-003  

### TB-06 — Workload → Host / agent

- **Crossing:** Any escape path from container to host namespaces, files, or agent credentials  
- **Posture:** Workload untrusted; escape is Critical (TM-IB-001)  
- **Assumption:** Kernel + OCI runtime correctly enforce configured isolation; hostile host root out of MVP software control  

### TB-07 — Publisher → Module registry

- **Crossing:** Module publish/ingest  
- **Must enforce:** Signature present and verifiable; deny unsigned; no execute at publish  
- **Related threats:** TM-MS-001, TM-MS-002, TM-MS-003  

### TB-08 — Human/service clients → Admin/API identity

- **Crossing:** Login/session/token establishment  
- **Must enforce:** Distinct roles; least privilege; session integrity  
- **Related threats:** TM-ID-002, TM-ID-003, TM-IN-001  

### TB-09 — CI/release → Deployed artifacts

- **Crossing:** Installation of plane/agent packages and policy of signed modules  
- **Must enforce:** Signed artifacts; security-floor versions; locked dependencies  
- **Related threats:** TM-UR-001, TM-UR-002, TM-CP-003  

### TB-10 — Audit export → External consumers

- **Crossing:** Log/audit shipping to SIEM or files  
- **Must enforce:** No secret values in exported payloads; honesty that MVP logs are not tamper-proof  
- **Related threats:** TM-LE-001, TM-LE-002, TM-LE-003  

---

## 4. Boundary diagram (intent)

```
                    TD-UNTRUSTED-NET
                           |
                         TB-01
                           v
                   TD-CONTROL-PLANE (Python)
                      |           |
                    TB-03       TB-02 (requests only; not grants)
                      v           |
                 TD-POSTGRES      |
                                  v
                          TB-04 (mTLS gRPC remote
                                 or auth UDS same-host)
                                  v
                          TD-NODE-AGENT (Rust)  <--- trusted enforcement
                                  |
                                TB-05
                                  v
                          TD-OCI-RUNTIME
                                  |
                                TB-06
                                  v
                            TD-WORKLOAD
```

No box in this diagram is implemented until corresponding code exists in the repository.

---

## 5. Data classification across boundaries

| Data class | May cross to DB? | May appear in logs? | May live in Python plane memory transiently? | Must be enforced/verified in Rust before execute? |
|------------|------------------|---------------------|-----------------------------------------------|---------------------------------------------------|
| Public module metadata | Yes | Yes | Yes | N/A |
| Policy documents | Yes | Yes (careful with sensitive attrs) | Yes | Yes (validation) |
| Artifact digest + signature metadata | Yes | Yes | Yes | Yes |
| Publisher/node/admin **secret values** | **No** | **No** | Only via secret API; never log | N/A (secrets not used as “module trust” substitutes) |
| Run allow intent from plane | Yes (as intent) | Yes | Yes | Yes — Rust must not treat as sufficient grant |
| Audit events | Yes | Yes (sink) | Yes | N/A |

---

## 6. Same-host vs remote transport boundary rules

| Deployment topology | Allowed plane↔node transport | Notes |
|---------------------|------------------------------|-------|
| Plane and agent on different hosts | Mutually authenticated gRPC only | UDS must not be exposed remotely |
| Plane and agent on same host | Authenticated UDS **or** mutually authenticated gRPC | UDS still requires authentication/authorization of peers |
| Mixed fleet | Per-link rules above | Configuration must fail closed if a remote link is mislabeled as local |

**Assumption:** Exact credential provisioning UX is defined in a later implementation ADR; it must preserve these topology rules.

---

## 7. Trust boundary violations (always Critical)

The following design choices are **forbidden** (fail review):

1. Python performs OCI isolation or decides cryptographic verify success that alone starts workloads.  
2. Node agent accepts plane allow without independent signature/policy validation.  
3. Agent self-grants permissions.  
4. Secrets stored in database records, fixtures, manifests, source, or logs.  
5. Remote node channel without mutual authentication.  
6. Production skip switch for verify-before-execute.  
7. Custom cryptography or custom sandbox replacing OCI.  
8. Documentation claiming attestation or tamper-proof logging without implementation evidence.

---

## 8. Assumptions

1. **Assumption:** Host root on TD-HOST-OS is honest for MVP threat coverage.  
2. **Assumption:** Operator-managed PostgreSQL and PKI meet organizational baselines.  
3. **Assumption:** OCI runtime correctness holds for the pinned versions.  
4. **Assumption:** Likelihood and monitoring thresholds will be refined after implementation telemetry exists.

---

## 9. Document control

Changes to TB-02 (Python/Rust enforcement) or TB-04 (transport topology rules) require updating ADR-0002 and the threat model in the same change set.
