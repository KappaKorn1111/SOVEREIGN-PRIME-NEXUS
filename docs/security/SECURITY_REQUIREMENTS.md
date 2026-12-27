# SOVEREIGN PRIME NEXUS™ — Security Requirements

**Status:** Normative security requirements (documentation phase)  
**Companions:** [THREAT_MODEL.md](./THREAT_MODEL.md), [TRUST_BOUNDARIES.md](./TRUST_BOUNDARIES.md), [ADR-0002](../decisions/ADR-0002-security-boundaries.md)  
**Repository status:** Requirements below are **binding design constraints** for future implementation. Unless marked **Present**, they are **not implemented** in the repository yet. Do not interpret this document as evidence that runtime controls ship today.

---

## 1. Purpose

Translate the threat model and standing engineering contract into testable security requirements for the control plane, node agents, modules, identity, networking, isolation, audit, and updates.

---

## 2. Cross-cutting non-negotiables

| ID | Requirement | Status |
|----|-------------|--------|
| SR-GEN-001 | Deny by default for modules, node actions, and API mutations | Planned |
| SR-GEN-002 | Fail closed on verification, policy, isolation, or auth failures | Planned |
| SR-GEN-003 | Least privilege for plane, agent, workload, and database roles | Planned |
| SR-GEN-004 | No module executes before verification and authorization (verify-before-execute) | Planned |
| SR-GEN-005 | No agent may grant itself permissions | Planned |
| SR-GEN-006 | No privileged operation may be performed from Python directly | Planned |
| SR-GEN-007 | Security-critical enforcement must be independently validated by Rust | Planned |
| SR-GEN-008 | **Python cannot bypass Rust enforcement** | Planned (normative invariant) |
| SR-GEN-009 | Never implement custom cryptography; use vetted libraries and OS facilities only | Planned |
| SR-GEN-010 | **Never place secrets in source code, manifests, logs, test fixtures, or database records** | Planned |
| SR-GEN-011 | Do not claim hardware-backed attestation unless implemented and verified in-repo | Present (documentation honesty rule) |
| SR-GEN-012 | Do not claim tamper-proof logging unless external immutable storage is implemented and verified | Present (documentation honesty rule) |

**Cross-doc tension:** ADR-0001 / product charter language historically focused on plaintext DB *exports*. **SR-GEN-010 is stricter and prevails for implementation:** secret *values* must not be stored in database records. Store handles/references only. See [THREAT_MODEL.md §9](./THREAT_MODEL.md).

---

## 3. Control-plane requirements (Python FastAPI)

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-CP-001 | All mutating API routes require authenticated, authorized identity; anonymous mutate denied | TM-CP-002 | Planned |
| SR-CP-002 | Admin UI is server-rendered Python templates by default; no JS SPA unless a later ADR proves necessity | Product boundary | Planned |
| SR-CP-003 | Control plane may record intended decisions but must treat node enforcement results as authoritative for execution truth | TM-CP-001, TM-NA-002 | Planned |
| SR-CP-004 | Dependencies locked; CI must fail without lockfiles once Python project exists | TM-CP-003 | Planned |
| SR-CP-005 | Production profile requires TLS for external admin/API listeners or fails closed / refuses start | TM-NW-002 | Planned |
| SR-CP-006 | Rate limits and bounded payloads on public interfaces | TM-DS-001 | Planned |
| SR-CP-007 | Plane must not invoke OCI runtimes, perform signature verification that alone authorizes execution, or flip host isolation knobs | SR-GEN-006, SR-GEN-007 | Planned |

---

## 4. Node-agent requirements (Rust)

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-NA-001 | Before any OCI workload start: verify module signature, validate authorization/policy, validate isolation profile—then start; any failure refuses start | TM-NA-001, TM-MS-001 | Planned |
| SR-NA-002 | Independently validate policy/authorization even if the control plane sent an allow | TM-NA-002, TM-CP-001 | Planned |
| SR-NA-003 | Provide no API or config path for self-elevation of agent permissions in production | TM-NA-003 | Planned |
| SR-NA-004 | Accept only allowlisted rootless OCI profiles; reject privileged/host-ns flags | TM-NA-004, TM-IB-001 | Planned |
| SR-NA-005 | Use only allowlisted OCI runtime path/identity; fail closed if missing | TM-IB-003 | Planned |
| SR-NA-006 | Enforce admission/concurrency caps | TM-DS-002 | Planned |
| SR-NA-007 | Enforce artifact size limits before expensive verify | TM-DS-003 | Planned |
| SR-NA-008 | Production builds must not include a skip-verify or skip-policy switch | TM-IN-002 | Planned |
| SR-NA-009 | Evaluate current policy and key revocation state at execution time; a stale or ambiguous plane decision refuses start | TM-CP-004 | Planned |
| SR-NA-010 | Interrupted runs become terminal and are never auto-resumed; retries are new runs through all gates; reused run identifiers are refused | TM-NA-005 | Planned |

---

## 5. Module supply-chain requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-MS-001 | Modules are signed; unsigned modules are ineligible for execution | TM-MS-001 | Planned |
| SR-MS-002 | Signature verification binds to canonical artifact digest using vetted crypto libraries | TM-MS-002 | Planned |
| SR-MS-003 | Signing private keys never appear in repo, manifests, logs, fixtures, or database records | TM-MS-003, TM-LE-002 | Planned |
| SR-MS-004 | Revoked keys/signatures cannot authorize new runs | TM-MS-003 | Planned |
| SR-MS-005 | Module registry stores metadata and content-addressed references—not publisher private keys | TM-MS-003 | Planned |
| SR-MS-006 | Policy can require declared dependency digests or an SBOM and deny modules without them; a valid signature is never treated as proof of benign content | TM-MS-004 | Planned |

---

## 6. Identity and credential requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-ID-001 | Distinct identities for humans (admin/operator/auditor), publishers, nodes, and automation | TM-ID-003 | Planned |
| SR-ID-002 | Node channel credentials are mutual for remote transport; stored outside DB value columns | TM-ID-001, TM-NW-001 | Planned |
| SR-ID-003 | Sessions are integrity-protected; logout/revocation is effective | TM-ID-002 | Planned |
| SR-ID-004 | Secret material only via external secret mechanisms; DB may store references/handles only | SR-GEN-010 | Planned |
| SR-ID-005 | Enrollment tokens are single-use, short-lived, and node-bound; re-enrollment revokes the previous node identity | TM-ID-004 | Planned |

**Assumption:** Concrete IdP/MFA/secret-store products are chosen in a later ADR; they must satisfy these properties.

---

## 7. Network and transport requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-NW-001 | Remote plane↔node communication uses mutually authenticated gRPC with Protocol Buffers | TM-NW-001 | Planned |
| SR-NW-002 | Authenticated Unix-domain sockets are permitted for **same-host local IPC only**, never as a remote trust mechanism | TM-NW-001 | Planned |
| SR-NW-003 | Auth failures on the plane↔node channel fail closed | TM-NW-001 | Planned |
| SR-NW-004 | Default workload egress is deny/allowlist-based when network policy features are enabled | TM-NW-003 | Planned |

---

## 8. Isolation-boundary requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-IB-001 | Workloads run under rootless OCI isolation via Podman/crun (or ADR-approved equivalent)—no custom sandbox | TM-IB-001 | Planned |
| SR-IB-002 | Dangerous capabilities (privileged, host PID/network, arbitrary host mounts) denied by default | TM-IB-001, TM-IB-002 | Planned |
| SR-IB-003 | Per-run isolation; shared writable mounts denied by default | TM-IB-002 | Planned |
| SR-IB-004 | Document residual kernel/OCI 0-day risk as assumption; do not market “unbreakable isolation” | Honesty rule | Present (docs) |

---

## 9. Insider, availability, and data-loss requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-IN-001 | Policy and security-config changes emit durable audit events with actor identity | TM-IN-001 | Planned |
| SR-IN-002 | No silent break-glass that disables signature or policy gates | TM-IN-002 | Planned |
| SR-DL-001 | Backup/restore runbooks for PostgreSQL metadata exist before production claims | TM-DL-001 | Planned |
| SR-DL-002 | Destructive bulk operations require elevated authorization and audit | TM-DL-002 | Planned |

---

## 10. Update and rollback requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-UR-001 | Platform update packages are signed and verified before install | TM-UR-002 | Planned |
| SR-UR-002 | Security-floor version prevents rollback to agents that omit critical gates | TM-UR-001 | Planned |
| SR-UR-003 | Protocol versions negotiate compatibility; mismatch fails closed | TM-UR-003 | Planned |

---

## 11. Logging and evidence requirements

| ID | Requirement | Threats addressed | Status |
|----|-------------|-------------------|--------|
| SR-LE-001 | Security-critical actions produce structured durable audit records | TM-LE-003 | Planned |
| SR-LE-002 | Audit DELETE is not granted to ordinary plane DB roles | TM-LE-001 | Planned |
| SR-LE-003 | MVP documentation and APIs must not describe audit logs as tamper-proof | TM-LE-001, SR-GEN-012 | Present (docs) |
| SR-LE-004 | Logs and audit payloads must not contain secret values | TM-LE-002, SR-GEN-010 | Planned |

---

## 12. Requirements traceability to verification

Critical requirements must map to planned tests (see also threat model §8):

| Requirement | Planned verification |
|-------------|----------------------|
| SR-GEN-008 / SR-NA-002 | Plane allow + policy/signature fail → node deny, no OCI start |
| SR-GEN-004 / SR-MS-001 | Unsigned module denied before OCI |
| SR-GEN-010 / SR-MS-003 / SR-LE-004 | Automated doc/schema/fixture scanners; no secret values in DB records |
| SR-NA-004 / SR-IB-002 | Privileged isolation requests denied |
| SR-NW-001 / SR-NW-002 | mTLS required remotely; UDS constrained to same-host in design tests/docs |
| SR-UR-001 / SR-UR-002 | Unsigned or below-floor updates denied |
| SR-GEN-005 / SR-NA-003 | Self-grant attempts rejected |

---

## 13. Assumptions

1. **Assumption:** Implementation ADRs will select concrete crypto suites, identity providers, and secret backends that satisfy these requirements without custom cryptography.
2. **Assumption:** Operators apply OS and OCI runtime patches.
3. **Assumption:** Until code lands, compliance is enforced by documentation tests in `tests/` that lock these invariants into the repository.

---

## 14. Document control

Material changes to non-negotiables require an ADR update (ADR-0002 or successor) and threat-model revision.
