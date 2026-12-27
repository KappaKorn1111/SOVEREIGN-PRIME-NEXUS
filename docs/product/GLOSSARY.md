# SOVEREIGN PRIME NEXUS™ — Glossary

**Status:** Normative terminology for product and architecture documents  
**Companions:** [PRODUCT_CHARTER.md](./PRODUCT_CHARTER.md), [MVP_SCOPE.md](./MVP_SCOPE.md), [ADR-0001](../decisions/ADR-0001-product-boundary.md)

Terms below define how words are used in this repository. Where a capability is not yet implemented, the definition still applies to **planned** behavior; it does not assert that the feature exists in code.

---

## A

**Administrative web interface (Admin UI)**  
Server-rendered HTML interface served by the Python control plane for operators to manage nodes, modules, policies, runs, and audit views. Progressive enhancement may be used; a JavaScript SPA is not the default and requires an ADR.

**Audit logging**  
Recording of security-relevant events (authentication/authorization outcomes, policy changes, module publish/verify results, run lifecycle, recovery actions) in structured form with durable storage. MVP audit logging is **durable and inspectable**, not automatically **tamper-proof**.

**Audit consumer**  
Human or external system that reads audit records (for example an administrator or SIEM integration).

---

## C

**Control plane**  
The Python (FastAPI) service that exposes APIs and the admin UI, orchestrates work requests, and persists metadata in PostgreSQL. It **must not** perform privileged isolation or security-critical enforcement itself.

**Charter phase**  
The documentation-first stage of the project where product boundaries are defined before runtime components exist. The repository may contain only documentation during this phase.

---

## D

**Deny by default**  
Security posture in which actions are refused unless an explicit authorizing policy and successful verification allow them.

**Durable metadata**  
Authoritative platform state stored in PostgreSQL (and referenced object storage where applicable), surviving process restarts.

---

## E

**Enforcement path (Rust)**  
The code path on the execution node (and related Rust tooling) that independently validates signatures, authorization, and isolation preconditions before a workload may run.

**Execution node (Node)**  
A Linux host running the Rust node agent and a supported rootless OCI runtime, eligible to execute authorized modules under policy.

---

## F

**Fail closed**  
On verification, policy, configuration, or isolation errors, the system refuses the operation rather than proceeding in a weakened mode.

---

## I

**Isolation supervisor**  
Rust component that starts, monitors, and stops workload isolation using an external OCI runtime. It does not implement a custom sandbox.

---

## L

**Least privilege**  
Each identity, process, and workload receives only the permissions required for its function—no more.

---

## M

**Module**  
A versioned, signed artifact that may be considered for execution only after signature verification and policy authorization.

**Module registry**  
Control-plane–managed metadata about modules (identity, version, signature metadata, eligibility). Blob storage location is subject to a later ADR.

**MVP (Minimum Viable Product)**  
The first self-hosted Linux milestone defined in [MVP_SCOPE.md](./MVP_SCOPE.md): control plane, multi-node Rust agents, PostgreSQL, signed modules, policy-governed isolated execution, admin UI, audit logging, and recovery workflows—with tests and signed artifacts.

---

## N

**Node agent**  
Rust process on each execution node responsible for local verification, policy enforcement validation, isolation supervision, and authenticated communication with the control plane. It must not grant itself permissions.

---

## O

**OCI isolation / rootless OCI runtime**  
Execution of workloads inside containers using a proven runtime such as Podman/crun (or an ADR-approved equivalent), preferably rootless, rather than a custom sandbox.

**Operator**  
Human responsible for deploying, monitoring, draining/recovering nodes, and following recovery runbooks.

---

## P

**Plane↔node channel**  
Authenticated communication channel between control plane and node agents (gRPC with Protocol Buffers and/or authenticated Unix-domain sockets—final choice requires an ADR).

**Policy**  
Declarative rules stating which identities may run which modules on which nodes under which constraints.

**Policy-governed execution**  
A run that proceeds only when policy evaluation and Rust-side enforcement validation succeed.

**Privileged operation**  
Any action that affects isolation boundaries, host security posture, cryptographic verification outcomes, or permission grants. Must not be performed from Python directly.

**Publisher**  
Human or CI identity that builds, signs, and submits modules to the platform.

---

## R

**Recovery workflow**  
Documented and supported procedure to restore safe operation after failures such as control-plane restart, node loss/reconnect, or interrupted runs.

**Reproducible build**  
A build process that, under documented constraints, produces equivalent artifacts suitable for release verification.

**Run**  
A single authorized attempt to execute a module on a node under a policy decision, including lifecycle states through terminal success or failure.

---

## S

**Secret hygiene**  
Practice of keeping secret material out of source code, manifests, logs, test fixtures, and plaintext database exports; secrets are supplied via approved external mechanisms (exact backend: later ADR).

**Signed artifact**  
A release or module object accompanied by a cryptographic signature produced with vetted (non-custom) cryptography, verifiable before trust or execution.

**SOVEREIGN PRIME NEXUS™**  
The product name for this self-hosted, policy-governed, Linux-first execution platform.

---

## T

**Tamper-proof logging**  
Audit storage with external immutability guarantees (for example WORM / object-lock). **Not** an MVP claim; must not be described as present unless implemented and verified.

**Trust assumption**  
A condition the security design relies on (for example honest host administrators). Documented in the product charter; violations fall outside the MVP threat model.

---

## V

**Verify-before-execute**  
Invariant: signature verification and authorization complete successfully before the isolation runtime starts the workload. No module executes before verification and authorization.
