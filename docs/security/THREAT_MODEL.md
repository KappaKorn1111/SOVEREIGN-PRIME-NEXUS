# SOVEREIGN PRIME NEXUS™ — Threat Model

**Status:** Authoritative security threat model (documentation phase)  
**Method:** STRIDE combined with abuse-case analysis  
**Companions:** [SECURITY_REQUIREMENTS.md](./SECURITY_REQUIREMENTS.md), [TRUST_BOUNDARIES.md](./TRUST_BOUNDARIES.md), [ADR-0002](../decisions/ADR-0002-security-boundaries.md), [PRODUCT_CHARTER.md](../product/PRODUCT_CHARTER.md), [ADR-0001](../decisions/ADR-0001-product-boundary.md)  
**Repository status:** As of this document’s adoption, the repository contains product charter docs and this security documentation set. **No control plane, node agent, isolation integration, signing pipeline, database schema, or CI enforcement runtime is implemented.** Every control and verification method below is **planned** unless explicitly marked otherwise. No capability described here is claimed as shipped.

---

## 0. Non-bypass invariant (normative)

**Python cannot bypass Rust enforcement.**

The Python control plane may prepare requests, persist metadata, and orchestrate workflows, but it **must not** perform privileged isolation, cryptographic verification outcomes, permission grants, or security-critical authorization decisions that allow execution. Security-critical enforcement is independently validated on the Rust node-agent (and related Rust tooling) path. A compromised, buggy, or malicious control-plane process that issues an “allow” must still be refused by the Rust enforcement path when signature, policy, isolation, or identity gates fail. See [ADR-0002](../decisions/ADR-0002-security-boundaries.md).

---

## 1. Scope and method

### 1.1 In scope

Major planned components (from product MVP boundary):

| Component | Role in threat model |
|-----------|----------------------|
| Python control plane (FastAPI) | API, orchestration, admin UI, metadata access |
| Administrative web interface | Server-rendered operator surface |
| PostgreSQL metadata store | Identities, policies, module registry metadata, runs, audit records |
| Rust node agent | Local verify-before-execute, policy enforcement validation, isolation supervision |
| Plane↔node channel | Authenticated remote gRPC **or** same-host authenticated Unix-domain sockets only |
| Module registry & signed modules | Artifact identity, signature metadata, eligibility |
| Signature verification (Rust) | Fail-closed verify-before-execute |
| Policy enforcement path (Rust) | Independent authorization validation |
| Isolation supervisor + rootless OCI runtime | Workload containment (Podman/crun class) |
| Audit logging | Durable structured security evidence (not claimed tamper-proof) |
| Recovery workflows | Re-enroll, restart, interrupted-run terminalization |
| Release / signing pipeline (planned) | Platform and module artifact authenticity |

### 1.2 Out of scope (this revision)

- Hardware-backed attestation (not implemented; not claimed)
- Tamper-proof / WORM audit backends (not implemented; not claimed)
- Multi-tenant SaaS shared control plane
- Non-Linux execution nodes
- Custom cryptography or custom sandbox runtimes

### 1.3 Analysis method

1. **Enumerate assets, actors, trust boundaries, and entry points.**
2. **Apply STRIDE** per component and boundary crossing: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.
3. **Derive abuse cases** (goal-oriented attacker stories) that cut across STRIDE categories.
4. **Record each threat** with all twelve required fields.
5. **Mark assumptions** explicitly where evidence is incomplete.
6. **Rate risk** using the bands in §1.4. Bands are set by consequence, so a low-likelihood threat can still be Critical; likelihood is recorded separately. Residual risk after planned controls is stated honestly.

### 1.4 Risk rating rubric

| Rating | Meaning |
|--------|---------|
| **Critical** | Direct unauthorized execution, privilege self-grant, isolation escape with host impact, or total loss of enforcement integrity |
| **High** | Credential/key compromise enabling widespread unauthorized action, or durable evidence destruction |
| **Medium** | Significant confidentiality/integrity degradation without immediate fleet-wide execution bypass |
| **Low** | Limited blast radius; detectable; recoverable with existing planned procedures |

**Likelihood** values: High / Medium / Low — relative to a motivated external attacker and a privileged insider, under stated assumptions. Likelihoods are **assumptions** until production telemetry exists.

### 1.5 Field legend (required on every threat)

Every threat record **must** include exactly these twelve fields:

1. Threat identifier  
2. Affected asset  
3. Attacker capability  
4. Attack precondition  
5. Impact  
6. Likelihood  
7. Risk rating  
8. Preventive control  
9. Detective control  
10. Recovery control  
11. Residual risk  
12. Verification method  

Controls and verification methods are labeled **Planned** when not yet implemented in the repository.

---

## 2. Assets

| Asset ID | Asset | Sensitivity |
|----------|-------|-------------|
| A-01 | Module signing keys / publisher credentials | Critical |
| A-02 | Node agent identity credentials (mTLS keys or equivalent) | Critical |
| A-03 | Control-plane admin / API credentials and sessions | Critical |
| A-04 | Policy definitions and authorization decisions | Critical |
| A-05 | Signed module artifacts and signature metadata | High |
| A-06 | PostgreSQL durable metadata (identities, policies, runs, registry refs) | High |
| A-07 | Audit / evidence records | High |
| A-08 | Isolation boundary of running workloads | Critical |
| A-09 | Host OS integrity on execution nodes | Critical |
| A-10 | Plane↔node protocol authenticity and integrity | Critical |
| A-11 | Platform release artifacts (agent, control-plane packages) | High |
| A-12 | Secret references / external secret-store handles (not secret values) | High |
| A-13 | Recovery procedures and backup integrity | High |

**Assumption:** Operators protect host root and PostgreSQL with organizational controls outside this platform’s MVP code.

---

## 3. Actors

| Actor ID | Actor | Intent / capability |
|----------|-------|---------------------|
| ACT-01 | External network attacker | Unauthenticated or weakly authenticated remote access attempts |
| ACT-02 | Compromised publisher / stolen signing key holder | Produce seemingly valid modules |
| ACT-03 | Malicious or compromised module workload | Escape isolation; attack peer workloads or host |
| ACT-04 | Compromised control-plane process / dependency | Forge orchestration “allows”; exfiltrate metadata |
| ACT-05 | Compromised or malicious node agent binary | Skip verification; self-elevate; disable audit |
| ACT-06 | Privileged insider (admin / operator with legitimate access) | Abuse authorized powers; alter policy; suppress evidence |
| ACT-07 | Auditor (read-only) | Primarily benign; may be targeted for session theft |
| ACT-08 | Supply-chain attacker (deps, OCI runtime, CI) | Inject malicious code into builds or runtime stack |
| ACT-09 | Honest-but-fallible operator | Misconfiguration causing deny failures or accidental exposure |

---

## 4. Trust boundaries

Normative detail: [TRUST_BOUNDARIES.md](./TRUST_BOUNDARIES.md). Summary:

| Boundary | From → To | Rule |
|----------|-----------|------|
| TB-01 | Untrusted network → Control plane | Authenticate; authorize; deny by default |
| TB-02 | Control plane (Python) → Rust enforcement | Python is **untrusted for enforcement**; Rust re-validates |
| TB-03 | Control plane → PostgreSQL | Least-privilege DB roles; no secret values in DB records |
| TB-04 | Plane ↔ Node agent | Mutual authentication for remote gRPC; authenticated UDS **same-host only** |
| TB-05 | Node agent → OCI runtime / workload | Verify + authorize before start; supervise; fail closed |
| TB-06 | Workload → Host / node agent | Isolation must not be escapable under configured profile (**Assumption:** OCI runtime correctly enforces) |
| TB-07 | Publisher → Module registry | Signature required; unsigned refused |
| TB-08 | Admin UI / API clients → Control plane | Human/service identity; session integrity |
| TB-09 | Build/CI → Release artifacts | Signed artifacts; locked dependencies (**Planned**) |
| TB-10 | Audit export → External consumers | No secret values exported; not claimed tamper-proof |

---

## 5. Entry points

| Entry ID | Entry point | Trust boundary |
|----------|-------------|----------------|
| EP-01 | Control-plane HTTP(S) API | TB-01, TB-08 |
| EP-02 | Admin web UI (server-rendered) | TB-01, TB-08 |
| EP-03 | Plane↔node gRPC (remote) | TB-04 |
| EP-04 | Plane↔node authenticated UDS (same-host only) | TB-04 |
| EP-05 | Module publish / registry ingest | TB-07 |
| EP-06 | Node agent local OCI / runtime control surface | TB-05, TB-06 |
| EP-07 | PostgreSQL client protocol (plane DB access) | TB-03 |
| EP-08 | Audit export / SIEM sink interfaces | TB-10 |
| EP-09 | Recovery / re-enrollment workflows | TB-04, TB-08 |
| EP-10 | Platform update / rollback package install | TB-09 |
| EP-11 | Operator host shell (out of band) | Host trust (**Assumption**) |

---

## 6. Abuse cases (cross-cutting)

| Abuse ID | Abuse case | Primary STRIDE | Related threats |
|----------|------------|----------------|-----------------|
| AC-01 | Attacker publishes unsigned or tampered module and causes execution | T, E | TM-MS-001, TM-MS-002, TM-NA-001 |
| AC-02 | Compromised Python plane instructs node to run disallowed module | E, S | TM-CP-001, TM-NA-002, TM-CP-004 |
| AC-03 | Workload escapes OCI isolation to host | E | TM-IB-001, TM-IB-003, TM-NA-004 |
| AC-04 | Attacker steals node or admin credentials and impersonates | S, I | TM-ID-001, TM-ID-002, TM-NW-001 |
| AC-05 | Insider alters policy then deletes audit evidence | T, R | TM-IN-001, TM-LE-001 |
| AC-06 | Flood plane or agents to prevent legitimate enforcement/ops | D | TM-DS-001, TM-DS-002 |
| AC-07 | Rollback to vulnerable agent that skips verification | T, E | TM-UR-001, TM-UR-002 |
| AC-08 | Backup corruption or deletion destroys recoverable state | T, D | TM-DL-001, TM-DL-002 |
| AC-09 | Attacker exploits recovery to admit a rogue node or replay a run | S, E | TM-ID-004, TM-NA-005 |

---

### 6.1 STRIDE classification by threat

Every threat in §7 is classified here. S = Spoofing, T = Tampering, R = Repudiation, I = Information disclosure, D = Denial of service, E = Elevation of privilege.

| Threat ID | Component | STRIDE |
|-----------|-----------|--------|
| TM-CP-001 | Control plane | T, E |
| TM-CP-002 | Control plane; admin UI | S, E |
| TM-CP-003 | Control plane | T, I, R |
| TM-CP-004 | Control plane; policy enforcement | T, E |
| TM-NA-001 | Node agent; signature verification | T, E |
| TM-NA-002 | Node agent; policy enforcement | S, E |
| TM-NA-003 | Node agent | E |
| TM-NA-004 | Isolation supervisor | E |
| TM-NA-005 | Recovery workflows; node agent | T, E |
| TM-MS-001 | Module registry; signature verification | T, E |
| TM-MS-002 | Module registry; signature verification | T, S |
| TM-MS-003 | Module signing | S, E |
| TM-MS-004 | Modules | T |
| TM-ID-001 | Node agent; plane↔node channel | S, I |
| TM-ID-002 | Admin UI | S, E |
| TM-ID-003 | Control plane | E |
| TM-ID-004 | Recovery workflows; plane↔node channel | S, E |
| TM-NW-001 | Plane↔node channel | S, T, I |
| TM-NW-002 | Control plane; admin UI | I |
| TM-NW-003 | Workload isolation | I |
| TM-IB-001 | OCI runtime | E |
| TM-IB-002 | OCI runtime | I, T |
| TM-IB-003 | Isolation supervisor | S, E |
| TM-IN-001 | Policy | T, E |
| TM-IN-002 | Node agent; policy enforcement | T, R |
| TM-DS-001 | Control plane | D |
| TM-DS-002 | Node agent | D |
| TM-DS-003 | Signature verification | D |
| TM-DL-001 | PostgreSQL | D, T |
| TM-DL-002 | PostgreSQL; module registry | T, D |
| TM-UR-001 | Release pipeline; node agent | T, E |
| TM-UR-002 | Release pipeline | S, T, E |
| TM-UR-003 | Plane↔node channel | D |
| TM-LE-001 | Audit logging; PostgreSQL | T, R |
| TM-LE-002 | Audit logging | I |
| TM-LE-003 | Audit logging | R |

---

## 7. Threat catalog

Threats are grouped by category. Every record includes all twelve required fields.

### 7.1 Control-plane threats

#### TM-CP-001 — Control plane issues unauthorized run allow

- **Threat identifier:** TM-CP-001
- **Affected asset:** A-04 Policy decisions; A-05 Modules; A-08 Isolation boundary
- **Attacker capability:** Compromised control-plane code, dependency, or admin API client that can create run requests marked “authorized” in metadata
- **Attack precondition:** Attacker can mutate control-plane state or responses toward nodes; node agent is reachable
- **Impact:** Attempted unauthorized execution; if Rust gates fail, workload may start without valid policy/signature
- **Likelihood:** Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Rust node agent independently re-validates signature and policy before isolation start; Python cannot bypass Rust enforcement; deny by default; fail closed
- **Detective control:** Planned: Audit events for policy decision, verify result, and run lifecycle with correlation IDs; mismatch alarms when plane “allow” meets node deny
- **Recovery control:** Planned: Quarantine affected modules/nodes; revoke sessions; re-deploy known-good plane; terminalize suspicious runs
- **Residual risk:** If the node agent binary itself is replaced (see TM-NA-001, TM-UR-002), this control fails; host-root attackers bypass software gates (**Assumption:** host admins are honest for MVP)
- **Verification method:** Planned test: inject forged plane allow for unsigned/unauthorized module; assert node refuses and OCI workload never starts; assert audit records deny

#### TM-CP-002 — Admin UI / API authentication bypass

- **Threat identifier:** TM-CP-002
- **Affected asset:** A-03 Admin credentials; A-06 Metadata
- **Attacker capability:** External attacker probing auth flaws, session fixation, or missing authz on mutating routes
- **Attack precondition:** Control plane exposed on a network; authn/authz incomplete or misconfigured
- **Impact:** Unauthorized policy/module/node mutation; secondary path to unauthorized runs
- **Likelihood:** Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Deny-by-default route authz; authenticated sessions; CSRF protections for cookie sessions; least-privilege roles; no anonymous mutating APIs
- **Detective control:** Planned: Auth failure and privilege-denied audit events; anomaly alerts on admin mutations
- **Recovery control:** Planned: Force session revocation; rotate credentials; restore metadata from backup if tampered
- **Residual risk:** Zero-day in web stack or operator mis-bind to public internet without TLS
- **Verification method:** Planned test: unauthenticated and cross-role requests to mutating endpoints return deny; no state change

#### TM-CP-003 — Control-plane dependency compromise

- **Threat identifier:** TM-CP-003
- **Affected asset:** A-06 Metadata; A-03 Credentials; A-07 Audit
- **Attacker capability:** Malicious or hijacked Python dependency used by FastAPI plane
- **Attack precondition:** Compromised package reaches the locked dependency set or lockfile is bypassed
- **Impact:** Data exfiltration, forged orchestration, silent audit suppression in plane-side writers
- **Likelihood:** Low
- **Risk rating:** High
- **Preventive control:** Planned: Locked dependencies; vetted upgrades; SBOM; minimize dependency surface; **Rust still enforces execution gates** so plane malware cannot alone authorize runs
- **Detective control:** Planned: Dependency advisory scanning in CI; unexpected outbound network from plane process
- **Recovery control:** Planned: Pin rollback to last-known-good lockfile; rotate credentials; rebuild from signed sources
- **Residual risk:** Novel supply-chain attacks before advisory publication
- **Verification method:** Planned test: CI fails on unlocked/unpinned deps; documentation/CI policy asserts lockfile required; execution still denied without Rust verify (integration)

#### TM-CP-004 — Orchestration race enabling double-run or stale allow

- **Threat identifier:** TM-CP-004
- **Affected asset:** A-04 Policy; run integrity
- **Attacker capability:** Attacker or buggy client races conflicting run requests / policy updates
- **Attack precondition:** Concurrent policy revoke and run schedule without atomic node-side checks
- **Impact:** Execution under revoked policy if node trusts stale plane decision
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Node evaluates current policy+signature at execution time (not cached plane trust); fail closed on ambiguity; lease/idempotency tokens for runs
- **Detective control:** Planned: Conflicting decision audit pairs; metrics on stale-token rejects
- **Recovery control:** Planned: Mark runs failed-closed; revoke module eligibility; operator review
- **Residual risk:** Clock skew and partition edge cases under incomplete leases (**Assumption:** clock sync is operator-provided)
- **Verification method:** Planned test: revoke policy while run request in flight; assert node deny and no OCI start

---

### 7.2 Node-agent threats

#### TM-NA-001 — Node skips verify-before-execute

- **Threat identifier:** TM-NA-001
- **Affected asset:** A-05 Modules; A-08 Isolation; A-01 trust in signatures
- **Attacker capability:** Modified agent logic, local debugger, or configuration that disables verification
- **Attack precondition:** Attacker can alter agent binary/config on node, or ship a build that omits the gate
- **Impact:** Arbitrary unsigned code execution in isolation (and escape risk thereafter)
- **Likelihood:** Low (requires node-level write) / High if builds omit gate
- **Risk rating:** Critical
- **Preventive control:** Planned: Verification gate hard-fail in Rust before any OCI start; no feature flag to skip in production builds; signed agent artifacts; deny by default
- **Detective control:** Planned: Startup log of the effective security configuration (self-reported by the agent; not attestation); missing verify-audit events alert; binary hash inventory
- **Recovery control:** Planned: Cordone node; redeploy signed agent; invalidate runs from that node
- **Residual risk:** Host root can always replace binaries (**Assumption:** honest host admins)
- **Verification method:** Planned test: attempt execution with missing/invalid signature; assert refuse before OCI invoke; unit test that production build paths have no skip switch

#### TM-NA-002 — Node trusts Python allow without independent policy validation

- **Threat identifier:** TM-NA-002
- **Affected asset:** A-04 Policy; enforcement integrity
- **Attacker capability:** Compromised plane or MITM forging allow decisions
- **Attack precondition:** Agent treats plane messages as authoritative for authorization
- **Impact:** Unauthorized execution — **Python would effectively bypass Rust**, which is forbidden
- **Likelihood:** Medium if incorrectly implemented
- **Risk rating:** Critical
- **Preventive control:** Planned: Rust independently validates authorization against policy material and signatures; plane messages are requests, not grants; **Python cannot bypass Rust enforcement**
- **Detective control:** Planned: Audit when plane recommendation disagrees with node decision
- **Recovery control:** Planned: Disconnect suspect plane credentials; rotate node keys; review policies
- **Residual risk:** Policy material delivery itself compromised in lockstep with signing keys (see identity/supply chain)
- **Verification method:** Planned test: plane sends allow with policy that denies; node refuses; test name/docs assert “Python cannot bypass Rust enforcement”

#### TM-NA-003 — Agent self-grants permissions

- **Threat identifier:** TM-NA-003
- **Affected asset:** A-04 Policy; A-02 Node identity
- **Attacker capability:** Malicious agent code path that expands its own permission set
- **Attack precondition:** Agent has a code path that mutates its grants without external authoritative policy
- **Impact:** Complete enforcement collapse on that node
- **Likelihood:** Low if designed correctly; Critical impact if present
- **Risk rating:** Critical
- **Preventive control:** Planned: No self-grant API; permissions only from signed policy/identity artifacts validated by Rust; least privilege; immutable local grant store except via verified updates
- **Detective control:** Planned: Audit all permission mutations; alert on self-originated grant attempts
- **Recovery control:** Planned: Wipe node enrollment; re-enroll with new identity; rotate keys
- **Residual risk:** Host-level patching of agent memory/disk
- **Verification method:** Planned test: agent API/config attempts to elevate self; assert reject; code invariant tests

#### TM-NA-004 — Isolation supervisor misuse (unsafe OCI flags)

- **Threat identifier:** TM-NA-004
- **Affected asset:** A-08 Isolation boundary; A-09 Host
- **Attacker capability:** Attacker influences run config to request privileged container flags, host mounts, or rootful runtime
- **Attack precondition:** Agent accepts attacker-controlled isolation parameters from plane or module metadata without allowlist
- **Impact:** Isolation escape or host takeover
- **Likelihood:** Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Strict allowlisted OCI profiles (rootless); reject privileged flags; Rust validates profile before invoke; deny by default
- **Detective control:** Planned: Audit isolation profile used; alert on reject of privileged requests
- **Recovery control:** Planned: Kill workload; cordon node; incident review
- **Residual risk:** OCI runtime bugs (**Assumption:** pinned proven runtime)
- **Verification method:** Planned test: request privileged/host-pid/host-net profile; assert deny and no runtime start

#### TM-NA-005 — Interrupted run replayed or resumed without re-authorization

- **Threat identifier:** TM-NA-005
- **Affected asset:** A-04 Policy; A-08 Isolation boundary; A-13 Recovery procedures
- **Attacker capability:** Attacker who can trigger or time a control-plane or agent restart, or replay a previously valid run request
- **Attack precondition:** Recovery logic resumes runs from stored state, or accepts an old run identifier, without repeating the execution gates
- **Impact:** Execution under a revoked policy or key; duplicate side effects from a double-run
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Interrupted runs move to a terminal failed state and are never auto-resumed; any retry is a new run that passes full Rust signature and policy validation; the node rejects reused run identifiers
- **Detective control:** Planned: Audit every recovery transition; alert on reused run identifiers and on runs left non-terminal after restart
- **Recovery control:** Planned: Terminate the replayed workload; mark the run failed; operator reviews side effects before retry
- **Residual risk:** External side effects completed before the interruption cannot be undone by the platform
- **Verification method:** Planned test: kill the agent mid-run, revoke the policy, restart; assert the run is terminal, does not resume, and a replayed identifier is refused before OCI start

---

### 7.3 Module-supply-chain threats

#### TM-MS-001 — Unsigned module executed

- **Threat identifier:** TM-MS-001
- **Affected asset:** A-05 Modules; A-08 Isolation
- **Attacker capability:** Submit or place unsigned module bytes and trigger a run
- **Attack precondition:** Verification gate missing, optional, or order-of-operations bug (execute then verify)
- **Impact:** Unauthorized code execution
- **Likelihood:** Medium without controls; Low with enforced gate
- **Risk rating:** Critical
- **Preventive control:** Planned: Module-signing mandatory; Rust verify-before-execute; no module executes before verification and authorization
- **Detective control:** Planned: Audit verify failures; metrics on unsigned reject rate
- **Recovery control:** Planned: Quarantine artifact; revoke publisher if repeated; terminalize runs
- **Residual risk:** Stolen valid signing key (TM-MS-003)
- **Verification method:** Planned test: unsigned module run attempt → deny before OCI; covers **module-signing** threat class

#### TM-MS-002 — Tampered signed module / signature substitution

- **Threat identifier:** TM-MS-002
- **Affected asset:** A-05 Modules; A-01 Signing trust
- **Attacker capability:** Modify module payload while replaying or swapping signature metadata
- **Attack precondition:** Verifier checks metadata only, wrong canonicalization, or accepts mismatched digests
- **Impact:** Malicious payload under trusted identity
- **Likelihood:** Medium without careful crypto use
- **Risk rating:** Critical
- **Preventive control:** Planned: Vetted crypto libraries only (no custom cryptography); verify signature over canonical artifact digest; fail closed on any mismatch
- **Detective control:** Planned: Audit digest+signer on publish and on execute verify
- **Recovery control:** Planned: Revoke module version; revoke keys if indicated; re-publish clean artifact
- **Residual risk:** Algorithm agility mistakes; compromised trusted keys
- **Verification method:** Planned test: bit-flip payload with intact old signature metadata → deny; valid signature → allow path only if policy permits

#### TM-MS-003 — Stolen module signing key

- **Threat identifier:** TM-MS-003
- **Affected asset:** A-01 Signing keys; A-05 Modules
- **Attacker capability:** Use stolen publisher key to sign malware
- **Attack precondition:** Key material exposed via CI logs, repo, DB records, or poor custody
- **Impact:** Fleet-wide trusted malware distribution
- **Likelihood:** Medium without secret hygiene
- **Risk rating:** Critical
- **Preventive control:** Planned: Keys in external secret mechanisms only; **never place secrets in source code, manifests, logs, test fixtures, or database records**; least-privilege CI OIDC/key roles; key hierarchy with revocation (**Assumption:** exact KMS/backend selected in later ADR)
- **Detective control:** Planned: Publish anomaly detection; mandatory audit on sign/publish; inventory of signers
- **Recovery control:** Planned: Revoke key; re-sign legitimate modules; blocklist signatures from revoked keys
- **Residual risk:** Undetected key theft before revocation
- **Verification method:** Planned test: docs/CI scanners assert no secret-like material in fixtures/DB migrations; revocation list denies previously valid key

#### TM-MS-004 — Malicious dependency inside module build

- **Threat identifier:** TM-MS-004
- **Affected asset:** A-05 Modules
- **Attacker capability:** Compromise upstream package used by a publisher’s module
- **Attack precondition:** Publisher signs a module that embeds compromised content
- **Impact:** Trusted execution of malicious logic inside isolation
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Publisher responsibility for module SBOM; platform policy may require declared digests; isolation least privilege; network egress controls on workloads (**Planned** policy knobs)
- **Detective control:** Planned: Runtime anomaly signals; audit of module hashes
- **Recovery control:** Planned: Revoke module version; drain workloads
- **Residual risk:** Signing does not equal benevolence of content
- **Verification method:** Planned test: policy deny for modules lacking required metadata when policy requires it; isolation profile rejects dangerous capabilities

---

### 7.4 Identity and credential threats

#### TM-ID-001 — Node identity credential theft / spoofed node

- **Threat identifier:** TM-ID-001
- **Affected asset:** A-02 Node credentials; A-10 Channel; A-06 Metadata
- **Attacker capability:** Present stolen node credentials to plane or peers
- **Attack precondition:** Node key stored insecurely, logged, or inserted into database records
- **Impact:** Fake node enrollment; intercept workloads; poison status
- **Likelihood:** Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Mutual authentication on remote channels; credentials via OS/secret store; **no secrets in database records**; least privilege file modes; rotation
- **Detective control:** Planned: Duplicate node identity alerts; impossible travel / multi-claim detection
- **Recovery control:** Planned: Revoke node identity; re-enroll; invalidate sessions
- **Residual risk:** Host compromise yields keys (**Assumption**)
- **Verification method:** Planned test: connection without valid client cert/identity denied; schema/docs tests forbid secret columns for raw key material

#### TM-ID-002 — Admin session hijack / credential stuffing

- **Threat identifier:** TM-ID-002
- **Affected asset:** A-03 Admin credentials
- **Attacker capability:** Steal session cookie/token or reuse leaked password
- **Attack precondition:** Weak session controls, XSS, or password reuse
- **Impact:** Full administrative control of plane metadata and orchestration requests
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Secure session cookies; CSRF defenses; optional MFA (**Assumption:** MFA mechanism TBD by identity ADR); lockout/rate limits; no secrets in logs
- **Detective control:** Planned: Login anomaly audit; concurrent session alerts
- **Recovery control:** Planned: Global session invalidate; password/key rotation
- **Residual risk:** Targeted phishing of admins
- **Verification method:** Planned test: session fixation and CSRF attempt suites; logout invalidates token

#### TM-ID-003 — Confused deputy via service identity

- **Threat identifier:** TM-ID-003
- **Affected asset:** A-04 Policy; A-12 Secret references
- **Attacker capability:** Trick a privileged service identity into performing actions on attacker’s behalf
- **Attack precondition:** Over-broad service roles; missing audience/intent binding on tokens
- **Impact:** Unauthorized policy or publish actions
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Least-privilege roles; explicit action scopes; deny by default; separate publisher vs admin vs node identities
- **Detective control:** Planned: Authz deny/allow audits with actor and action
- **Recovery control:** Planned: Revoke service credentials; review actions in window
- **Residual risk:** Human role design errors
- **Verification method:** Planned test: service identity cannot perform out-of-scope admin actions

#### TM-ID-004 — Recovery or re-enrollment abused to admit a rogue node

- **Threat identifier:** TM-ID-004
- **Affected asset:** A-02 Node credentials; A-10 Channel; A-13 Recovery procedures
- **Attacker capability:** Attacker who obtains an enrollment token, or persuades an operator to re-enroll a node under an existing identity
- **Attack precondition:** Enrollment tokens are long-lived or reusable, or re-enrollment leaves the previous node identity valid
- **Impact:** Rogue node receives module references and run requests, reports false status, and impersonates a legitimate node
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Single-use, short-lived enrollment tokens bound to an expected node; explicit operator approval; re-enrollment revokes the previous identity first; token values never stored in database records
- **Detective control:** Planned: Audit every enrollment attempt; alert on token reuse and on two live claims to one node identity
- **Recovery control:** Planned: Revoke the rogue identity; cordon the node; invalidate its runs; re-enroll the legitimate node
- **Residual risk:** An operator deceived into approving the wrong host (**Assumption:** operators verify host identity out of band)
- **Verification method:** Planned test: reused, expired, and wrong-node tokens are refused; the old identity is denied after re-enrollment

---

### 7.5 Network threats

#### TM-NW-001 — MITM on plane↔node channel

- **Threat identifier:** TM-NW-001
- **Affected asset:** A-10 Channel; A-04 Policy; A-05 Modules references
- **Attacker capability:** Intercept or modify traffic between plane and nodes
- **Attack precondition:** Channel lacks mutual authentication or uses plaintext remote transport
- **Impact:** Forged commands, false health, credential theft
- **Likelihood:** High on untrusted networks without mTLS
- **Risk rating:** Critical
- **Preventive control:** Planned: Remote node communication uses **mutually authenticated gRPC (Protocol Buffers)**; **authenticated Unix-domain sockets are same-host local IPC only** (never as a remote trust substitute); fail closed on auth errors
- **Detective control:** Planned: TLS/auth failure metrics; unexpected peer identity alerts
- **Recovery control:** Planned: Rotate channel credentials; isolate network segment; replay-safe command IDs
- **Residual risk:** Compromised private CA (**Assumption:** operator PKI hygiene)
- **Verification method:** Planned test: peer with wrong cert denied; document/assert UDS not used for remote; integration test mTLS required

#### TM-NW-002 — Exposure of admin API without TLS

- **Threat identifier:** TM-NW-002
- **Affected asset:** A-03 Credentials; A-06 Metadata
- **Attacker capability:** Passive network observer on admin path
- **Attack precondition:** Operator deploys plane on cleartext HTTP across untrusted network
- **Impact:** Credential and metadata disclosure
- **Likelihood:** Medium (misconfiguration)
- **Risk rating:** High
- **Preventive control:** Planned: Document TLS requirement; prefer deny/warn in production config profiles; HSTS where applicable
- **Detective control:** Planned: Startup config audit warning when TLS disabled in production mode
- **Recovery control:** Planned: Rotate all exposed credentials; enable TLS
- **Residual risk:** Operators forcing insecure mode
- **Verification method:** Planned test: production profile refuses or loudly fails closed without TLS settings (**Assumption:** exact config flag names TBD in implementation)

#### TM-NW-003 — Workload egress abuse

- **Threat identifier:** TM-NW-003
- **Affected asset:** Organizational network; A-08 Isolation intent
- **Attacker capability:** Malicious module uses network to exfiltrate or attack internals
- **Attack precondition:** Isolation profile allows broad egress
- **Impact:** Data theft; lateral movement from workload
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Default-deny egress policy knobs for workloads; least privilege network; operator-approved allowlists
- **Detective control:** Planned: Runtime network deny logs; unusual destination metrics
- **Recovery control:** Planned: Kill workload; tighten profile; revoke module
- **Residual risk:** Required-allowlist destinations that are themselves compromised
- **Verification method:** Planned test: default profile blocks unapproved egress when feature enabled

---

### 7.6 Isolation-boundary threats

#### TM-IB-001 — Isolation escape (container breakout)

- **Threat identifier:** TM-IB-001
- **Affected asset:** A-08 Isolation; A-09 Host; A-02 Node credentials
- **Attacker capability:** Exploit OCI runtime/kernel to escape container
- **Attack precondition:** Vulnerable runtime, dangerous profile, or shared kernel exploit
- **Impact:** Host compromise; agent key theft; disable enforcement
- **Likelihood:** Low–Medium depending on patch level
- **Risk rating:** Critical
- **Preventive control:** Planned: Rootless OCI via proven Podman/crun class; no custom sandbox; pinned versions; restrictive profiles; no privileged pods; kernel patching is operator duty (**Assumption**)
- **Detective control:** Planned: Unexpected host processes spawned from runtime; seccomp/audit anomalies
- **Recovery control:** Planned: Isolate host; rotate all node secrets; rebuild host; revoke modules
- **Residual risk:** 0-days in kernel/runtime — **isolation-escape** remains a residual critical class
- **Verification method:** Planned test: escape-oriented capability requests denied; conformance tests that privileged flags never pass agent allowlist; document residual kernel risk as assumption

#### TM-IB-002 — Cross-workload interference / breakout to peer

- **Threat identifier:** TM-IB-002
- **Affected asset:** A-08 Isolation; confidentiality of other runs
- **Attacker capability:** Malicious workload reads peer mounts or IPC
- **Attack precondition:** Shared volumes, weak UID mapping, or overly permissive shared namespaces
- **Impact:** Cross-tenant-like leakage on a single node (even in single-org deployments)
- **Likelihood:** Medium under misconfiguration
- **Risk rating:** High
- **Preventive control:** Planned: Per-run isolation; no shared writable mounts by default; deny by default volume policy
- **Detective control:** Planned: Policy rejects for shared-mount requests; audit
- **Recovery control:** Planned: Terminate runs; rotate any exposed secrets referenced by workloads
- **Residual risk:** Operator-forced shared mounts for legacy apps
- **Verification method:** Planned test: peer path access attempt fails under default profile

#### TM-IB-003 — Agent invokes non-rootless / unapproved runtime

- **Threat identifier:** TM-IB-003
- **Affected asset:** A-08 Isolation; A-09 Host
- **Attacker capability:** Point agent at attacker-controlled runtime binary
- **Attack precondition:** Runtime path configurable without authenticity checks
- **Impact:** Fake isolation; host execution with agent privileges
- **Likelihood:** Low–Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Allowlisted runtime path/hash; signed platform config; fail closed if runtime missing/unverified
- **Detective control:** Planned: Startup audit of runtime identity/version
- **Recovery control:** Planned: Stop agent; restore config; rotate credentials
- **Residual risk:** Host root replacing allowlisted binary content
- **Verification method:** Planned test: swapped runtime path rejected; agent refuses to start workloads

---

### 7.7 Insider threats

#### TM-IN-001 — Malicious admin weakens policy to allow malware module

- **Threat identifier:** TM-IN-001
- **Affected asset:** A-04 Policy; A-05 Modules; A-07 Audit
- **Attacker capability:** Legitimate admin credentials used to broaden allow rules
- **Attack precondition:** Insider access; insufficient dual control
- **Impact:** Authorized-looking execution of harmful modules
- **Likelihood:** Low–Medium
- **Risk rating:** High
- **Preventive control:** Planned: Least-privilege admin roles; change dual-control for high-risk policy (**Assumption:** dual-control may be post-MVP); signed policy artifacts validated on node
- **Detective control:** Planned: Audit of policy diffs (durable DB audit—**not** claimed WORM); SIEM export
- **Recovery control:** Planned: Revert policy; revoke modules; session kill; HR/ops process
- **Residual risk:** Collusion among multiple admins; audit DB tampering (TM-LE-001)
- **Verification method:** Planned test: policy change emits audit with actor; node still enforces signature independently

#### TM-IN-002 — Operator disables security gates via “break glass” without record

- **Threat identifier:** TM-IN-002
- **Affected asset:** Enforcement integrity; A-07 Audit
- **Attacker capability:** Insider toggles unsafe config
- **Attack precondition:** Existence of an undocumented bypass switch
- **Impact:** Silent loss of verify-before-execute
- **Likelihood:** Medium if bypasses exist
- **Risk rating:** Critical
- **Preventive control:** Planned: No production bypass for signature/policy gates; any emergency procedure requires documented dual control and audit; fail closed
- **Detective control:** Planned: Security-configuration change logs; alert on non-default security config
- **Recovery control:** Planned: Restore secure config from signed baseline; invalidate runs
- **Residual risk:** Host-level binary patching outside platform controls
- **Verification method:** Planned test: assert no env/config flag skips verify in production builds; attempted break-glass without authorization fails

---

### 7.8 Denial-of-service risks

#### TM-DS-001 — API / control-plane resource exhaustion

- **Threat identifier:** TM-DS-001
- **Affected asset:** Control-plane availability; A-06 Metadata access
- **Attacker capability:** Flood HTTP API or expensive queries
- **Attack precondition:** Plane exposed; insufficient rate limits
- **Impact:** Operators cannot enroll, revoke, or recover; safety ops delayed (availability—not direct bypass)
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Rate limiting; auth before expensive work; bounded query sizes; deny by default on anonymous heavy endpoints
- **Detective control:** Planned: Latency/error metrics; saturation alerts
- **Recovery control:** Planned: Shed load; block offenders; scale vertically/horizontally per ops runbooks (**Assumption:** HA is post-MVP)
- **Residual risk:** Large botnet vs single plane MVP topology
- **Verification method:** Planned test: rate limiter rejects excess; unauth flood does not exhaust authenticated critical path disproportionately

#### TM-DS-002 — Node agent overwhelm / run queue bomb

- **Threat identifier:** TM-DS-002
- **Affected asset:** Node availability; A-08 Isolation capacity
- **Attacker capability:** Schedule excessive runs to exhaust CPU/disk/pids
- **Attack precondition:** Policy allows unbounded concurrency for attacker-controlled identity
- **Impact:** Legitimate workloads denied; delayed enforcement of drains
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Per-node concurrency caps; admission control; least privilege on who may schedule
- **Detective control:** Planned: Queue depth metrics; OOM/pid audit
- **Recovery control:** Planned: Cordon node; cancel runs; raise caps only deliberately
- **Residual risk:** Shared noisy-neighbor within allowed caps
- **Verification method:** Planned test: exceeding cap refuses new runs fail closed

#### TM-DS-003 — Cryptographic verify CPU DoS with huge artifacts

- **Threat identifier:** TM-DS-003
- **Affected asset:** Node CPU; verify path availability
- **Attacker capability:** Submit huge or pathological artifacts to verification
- **Attack precondition:** Unbounded artifact size accepted before cheap checks
- **Impact:** Verify path stalls; node appears down
- **Likelihood:** Medium
- **Risk rating:** Medium
- **Preventive control:** Planned: Enforce size limits before verify; streaming digest with caps; fail closed
- **Detective control:** Planned: Reject metrics for oversize artifacts
- **Recovery control:** Planned: Drop connection; ban publisher temporarily
- **Residual risk:** Distributed slowloris-style verify requests
- **Verification method:** Planned test: oversize module rejected prior to expensive verify

---

### 7.9 Data-loss risks

#### TM-DL-001 — PostgreSQL catastrophic loss without restore

- **Threat identifier:** TM-DL-001
- **Affected asset:** A-06 Metadata; A-07 Audit; A-13 Backups
- **Attacker capability:** Ransomware operator error, or disk failure
- **Attack precondition:** No tested backups; single DB instance
- **Impact:** Loss of policies, registry, enrollment, audit evidence
- **Likelihood:** Medium without ops discipline
- **Risk rating:** High
- **Preventive control:** Planned: Documented backup; least-privilege DB access; **no secrets in database records** (reduces value of DB theft and avoids secret loss-via-DB)
- **Detective control:** Planned: Backup job monitoring; integrity checks
- **Recovery control:** Planned: Tested restore runbook; re-enroll nodes if identities lost; re-publish modules from publisher archives
- **Residual risk:** Backups also destroyed (**Assumption:** offsite backup is operator-owned)
- **Verification method:** Planned test: restore drill checklist in docs; automated schema backup smoke when implementation lands

#### TM-DL-002 — Accidental mass policy/module deletion

- **Threat identifier:** TM-DL-002
- **Affected asset:** A-04 Policy; A-05 Registry metadata
- **Attacker capability:** Insider mistake or script bug with admin rights
- **Attack precondition:** Destructive API without confirmation/soft-delete
- **Impact:** Fleet cannot run legitimate workloads (fail closed → availability loss)
- **Likelihood:** Medium
- **Risk rating:** Medium
- **Preventive control:** Planned: Soft-delete; change windows; least privilege; confirmation for bulk destructive ops
- **Detective control:** Planned: Audit on deletes; anomaly on bulk mutation
- **Recovery control:** Planned: Restore from backup; undelete flows
- **Residual risk:** Hard delete after backup retention expiry
- **Verification method:** Planned test: bulk delete requires elevated role and emits audit

---

### 7.10 Update and rollback risks

#### TM-UR-001 — Rollback to agent that skips security gates

- **Threat identifier:** TM-UR-001
- **Affected asset:** A-11 Platform artifacts; enforcement integrity
- **Attacker capability:** Insider or attacker forces install of older vulnerable agent
- **Attack precondition:** Rollback allowed without minimum-security-version checks
- **Impact:** Re-introduces verify bypass or self-grant bugs
- **Likelihood:** Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Signed updates; minimum enforced security version; refuse rollback below floor; fail closed
- **Detective control:** Planned: Agent version inventory audit; alert on downgrade attempts
- **Recovery control:** Planned: Force upgrade; cordon downgraded nodes; invalidate runs
- **Residual risk:** Host-level install outside platform updater
- **Verification method:** Planned test: attempt rollback below security floor → deny; signature required on packages

#### TM-UR-002 — Malicious update package accepted

- **Threat identifier:** TM-UR-002
- **Affected asset:** A-11 Platform artifacts; A-09 Host via agent
- **Attacker capability:** Deliver trojaned agent/plane package
- **Attack precondition:** Update channel lacks signature verification or uses custom crypto
- **Impact:** Fleet-wide enforcement subversion
- **Likelihood:** Low–Medium
- **Risk rating:** Critical
- **Preventive control:** Planned: Signed release artifacts with vetted crypto only; verify before install; locked reproducible builds
- **Detective control:** Planned: Release provenance logs; hash mismatch alerts
- **Recovery control:** Planned: Revoke release key; pin last-known-good; rebuild
- **Residual risk:** Compromise of release signing key
- **Verification method:** Planned test: unsigned or bad-signature update refused

#### TM-UR-003 — Partial upgrade split-brain protocol

- **Threat identifier:** TM-UR-003
- **Affected asset:** A-10 Channel; availability
- **Attacker capability:** Opportunistic; or accidental during rolling upgrade
- **Attack precondition:** Plane and agents on incompatible protocol without negotiation
- **Impact:** Nodes offline; cannot push revocations
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Versioned protobuf APIs; compatible negotiation; drain/upgrade procedure
- **Detective control:** Planned: Protocol mismatch metrics
- **Recovery control:** Planned: Rollback plane or finish agent upgrade per runbook
- **Residual risk:** Emergency hotfixes skipping drain
- **Verification method:** Planned test: mismatched version handshake fails closed with clear error

---

### 7.11 Logging and evidence risks

#### TM-LE-001 — Audit evidence deletion or alteration

- **Threat identifier:** TM-LE-001
- **Affected asset:** A-07 Audit records
- **Attacker capability:** Malicious admin or compromised plane DB credentials
- **Attack precondition:** Audit stored only in mutable PostgreSQL without external immutable store
- **Impact:** Repudiation; incident blindness
- **Likelihood:** Medium
- **Risk rating:** High
- **Preventive control:** Planned: Durable audit append API with restricted DELETE privileges; export to SIEM; **do not claim tamper-proof logging** until external immutable storage is implemented and verified
- **Detective control:** Planned: Detect gaps in monotonic audit IDs/timestamps; dual-sink where configured
- **Recovery control:** Planned: Restore audit from backups/SIEM; incident declaration
- **Residual risk:** MVP audit is **not** tamper-proof — residual repudiation risk is accepted and disclosed
- **Verification method:** Planned test: least-privilege DB role cannot DELETE audit without break-glass role; honesty docs assert non-tamper-proof status

#### TM-LE-002 — Secrets leaking into logs or audit payloads

- **Threat identifier:** TM-LE-002
- **Affected asset:** A-01, A-02, A-03 credentials; A-12
- **Attacker capability:** Read logs; compromised log sink
- **Attack precondition:** Code logs tokens, keys, or raw secrets; or secrets stored in DB records then dumped
- **Impact:** Credential compromise cascade
- **Likelihood:** Medium without discipline
- **Risk rating:** Critical
- **Preventive control:** Planned: Redaction libraries; structured log allowlists; **never place secrets in source code, manifests, logs, test fixtures, or database records**; secret references only
- **Detective control:** Planned: Secret-scanning in CI against repo and sample log fixtures; runtime pattern detectors where feasible
- **Recovery control:** Planned: Rotate all possibly exposed secrets; purge log sinks
- **Residual risk:** Novel secret formats escaping scanners
- **Verification method:** Planned test: intentional secret values never appear in rendered audit fixtures; CI scanner on repo; schema forbids secret payload columns

#### TM-LE-003 — Insufficient audit coverage for security decisions

- **Threat identifier:** TM-LE-003
- **Affected asset:** A-07 Audit; investigative capability
- **Attacker capability:** Relies on missing evidence after attack
- **Attack precondition:** Verify/policy/admin actions not logged
- **Impact:** Cannot prove deny/allow outcomes; weak IR
- **Likelihood:** Medium during early implementation
- **Risk rating:** High
- **Preventive control:** Planned: Mandatory audit events for authn/authz, policy change, module publish/verify, run lifecycle, recovery actions
- **Detective control:** Planned: Continuous check that critical actions emit events (canary)
- **Recovery control:** Planned: Patch logging holes; reconstruct from secondary metrics where possible
- **Residual risk:** Lost logs under TM-DL-001
- **Verification method:** Planned test: each critical action in integration suite expects audit record fields present

---

## 8. Critical threat → planned control → planned test matrix

Every **Critical** threat must have a planned preventive control and a planned verification test. Summary:

| Threat ID | Planned preventive control (summary) | Planned verification test (summary) |
|-----------|--------------------------------------|-------------------------------------|
| TM-CP-001 | Rust re-validates; Python cannot bypass Rust | Forged plane allow + unsigned module → node deny, no OCI start |
| TM-CP-002 | Deny-by-default API authz | Unauth/cross-role mutating calls denied |
| TM-NA-001 | Hard verify-before-execute in Rust | Invalid signature never reaches OCI |
| TM-NA-002 | Independent Rust policy validation | Plane allow + policy deny → node deny |
| TM-NA-003 | No self-grant paths | Self-elevation attempts rejected |
| TM-NA-004 | Allowlisted rootless OCI profiles | Privileged profile requests denied |
| TM-MS-001 | Mandatory module signing + verify | Unsigned module denied |
| TM-MS-002 | Vetted crypto; digest+signature bind | Tampered payload denied |
| TM-MS-003 | No secrets in DB/repo/logs; key custody | Secret scanners; revocation denies key |
| TM-ID-001 | mTLS/identity; no secrets in DB records | Bad node identity denied |
| TM-NW-001 | Mutually authenticated gRPC; UDS same-host only | Wrong cert denied |
| TM-IB-001 | Rootless proven OCI; restrictive profiles | Dangerous caps denied; residual documented |
| TM-IB-003 | Allowlisted runtime path | Swapped runtime rejected |
| TM-IN-002 | No production gate bypass | Skip-verify flags absent/denied |
| TM-UR-001 | Signed updates + security version floor | Downgrade below floor denied |
| TM-UR-002 | Verify signed packages before install | Bad signature update refused |
| TM-LE-002 | Secret hygiene across sinks | Secrets absent from logs/fixtures/DB |

---

## 9. Assumptions and residual limitations

Items below are **assumptions** (unverified in this repository’s runtime—because runtime is not yet implemented) or accepted residual risks:

1. **Assumption:** Host administrators with root on nodes are in-scope trusted for MVP; hostile root defeats local isolation and agent integrity.
2. **Assumption:** PostgreSQL confidentiality/integrity is operated correctly by the deployer (network ACL, auth, backups).
3. **Assumption:** OCI runtime (Podman/crun class) correctly enforces the configured isolation profile; the platform will not invent a sandbox.
4. **Assumption:** Exact secret-store product, identity provider, and policy language are selected in later ADRs; this model constrains properties those ADRs must satisfy.
5. **Assumption:** Operator-provided PKI/TLS material is not compromised.
6. **Assumption:** Likelihood ratings will be recalibrated with production telemetry; current likelihoods are expert estimates only.
7. **Residual:** MVP audit logging is durable but **not** tamper-proof.
8. **Residual:** Hardware-backed attestation is **not** provided.
9. **Residual:** Kernel/OCI 0-day isolation escapes remain possible despite rootless profiles.
10. **Cross-doc tension (standing contract vs charter wording):** The standing engineering contract requires **no secrets in database records**. ADR-0001 / PRODUCT_CHARTER currently emphasize avoiding secrets in plaintext DB *exports* / logged values. **This threat model and SECURITY_REQUIREMENTS enforce the stricter standing contract** (no secret values in DB records at all). Charter docs were intentionally not rewritten in this change; a future charter erratum should align wording.

---

## 10. Document control

| Field | Value |
|-------|-------|
| Claims rule | Absence of implementation code means controls are **planned**, not shipped |
| Update trigger | New major component, protocol ADR, or material STRIDE finding |
| Normative security companions | SECURITY_REQUIREMENTS.md, TRUST_BOUNDARIES.md, ADR-0002 |
