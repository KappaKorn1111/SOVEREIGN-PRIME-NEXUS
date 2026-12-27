# SOVEREIGN PRIME NEXUS™ — Data Flows and Control Flows

**Status:** Normative data/control-flow definition (documentation phase)  
**Companions:** [REFERENCE_ARCHITECTURE.md](./REFERENCE_ARCHITECTURE.md), [COMPONENT_BOUNDARIES.md](./COMPONENT_BOUNDARIES.md), [DEPLOYMENT_TOPOLOGY.md](./DEPLOYMENT_TOPOLOGY.md), [ADR-0003](../decisions/ADR-0003-python-rust-boundary.md), [TRUST_BOUNDARIES.md](../security/TRUST_BOUNDARIES.md)  
**Repository status:** Flows describe **planned** behavior. No runtime implements these paths yet. Nothing here is claimed as shipped. AuthN/AuthZ locations, storage rules, and enforcement checkpoints below are **planned** until corresponding code exists.

---

## 1. Purpose

Document data flows, control flows, API/IPC boundaries, storage ownership, and the authentication/authorization location for every network connection.

---

## 2. Storage ownership

| Store | Primary ownership | Data permitted | Data forbidden |
|-------|-------------------|----------------|----------------|
| PostgreSQL | PostgreSQL | Non-secret identity attributes, policy documents, module registry metadata, content digests, signature metadata, run records, audit events, **secret references/handles only** | Secret **values** (passwords, private keys, session secrets, API tokens, raw key material) per `SR-GEN-010` |
| Artifact storage | External | Module and platform blobs | Signing private keys; unauthenticated public write |
| External IdP / KMS | External | Credentials, keys, tokens | N/A (source of secrets—must not copy values into DB/logs) |
| Node local cache | Rust | Digests, policy snapshots, non-secret run scratch | Self-granted privileges; plaintext long-term secret dumps |
| Plane process memory | Python | Transient handles and metadata | Logging or persisting secret values |

**Rule:** Never place secrets in source code, manifests, logs, test fixtures, or database records. Database columns may hold references/handles only—never secret values in database records.

---

## 3. Network connections — AuthN and AuthZ locations

Every network (or IPC) connection has an explicit authentication location and authorization location.

| ID | Connection | From → To | Transport | Authentication location | Authorization location | Topology |
|----|------------|-----------|-----------|-------------------------|------------------------|----------|
| NC-01 | Admin UI / API | Browser/client → Administrative UI / Sovereign Control Plane | HTTPS | Control plane session/token validation (TB-01, TB-08); IdP as configured | Control plane RBAC before any mutate | Operator network |
| NC-02 | Metadata SQL | Sovereign Control Plane → PostgreSQL | PostgreSQL wire (TLS in production profiles) | DB role credentials retrieved via external secret handle (TB-03) | Least-privilege DB roles/grants | Private DB path |
| NC-03 | Plane↔node remote | Control plane client → NEXUS Network Matrix | Mutually authenticated gRPC + protobuf | mTLS peer authentication at NEXUS Network Matrix accept (TB-04) | Trusted Runtime Authority for execution-affecting RPCs; plane RBAC for enqueue | **Multi-host remote** |
| NC-04 | Plane↔node local | Control plane client → NEXUS Network Matrix | Authenticated Unix-domain socket | UDS peer authentication at accept (TB-04) | Same as NC-03 for execution-affecting calls | **Same-host local IPC only**; never multi-host |
| NC-05 | Artifact publish/fetch | Plane/node → Artifact storage | HTTPS/object API | Storage credentials / signed URLs from external KMS handles | Storage IAM + plane publish RBAC (TB-07) | Private/authenticated object access |
| NC-06 | Identity federation | Client/plane → External identity provider | HTTPS/OIDC (or ADR-approved) | IdP authentication protocols | IdP policies + plane role mapping (TB-08) | External |
| NC-07 | Secret retrieve | Plane/agent → External KMS/secret manager | Provider API (mTLS/HTTPS) | KMS/client auth | KMS policies; callers get handles/values into memory only—**not** DB value columns | External |
| NC-08 | Audit export | Sentinel Intelligence Layer → SIEM/files | TLS or local file | Export channel credentials (TB-10) | Plane RBAC for who may export; payloads without secrets | Operator-defined |
| NC-09 | Node → OCI runtime | Prime Isolation Fabric → OCI runtime | Local process/API | Host local; runtime binary allowlist | Isolation profile allowlist enforced in Rust before invoke (TB-05) | Local node only |

**UDS constraint (normative):** Authenticated Unix-domain sockets are restricted strictly to same-host local IPC. They must never be used as a multi-host or remote trust mechanism. Misconfiguration that labels a remote link as local must **fail closed**.

---

## 4. Data flow catalog

### 4.1 Module publish (TB-07)

```mermaid
flowchart LR
  Pub[Publisher] -->|NC-01 AuthN/AuthZ| CP[Sovereign Control Plane]
  CP -->|metadata + digest refs| PG[(PostgreSQL)]
  CP -->|blob bytes NC-05| Art[Artifact storage]
  CP -->|audit| Sent[Sentinel Intelligence Layer]
  Sent --> PG
```

- Unsigned modules are ineligible for later execution.  
- Publish does **not** execute.  
- Signature private keys never enter PostgreSQL or logs.

### 4.2 Policy update

```mermaid
flowchart LR
  Admin[Administrator] -->|NC-01| UI[Administrative UI]
  UI --> CP[Sovereign Control Plane]
  CP -->|policy document| PG[(PostgreSQL)]
  CP --> Sent[Sentinel Intelligence Layer]
  Sent -->|durable audit| PG
```

- Plane stores policy documents.  
- Nodes validate policy independently at execute time (TB-02).  
- Policy changes emit durable audit events with actor identity (`SR-IN-001`).

### 4.3 Authorized run (happy path)

```mermaid
sequenceDiagram
  participant C as Client
  participant CP as Control Plane
  participant O as Orchestration Engine
  participant PG as PostgreSQL
  participant A as Artifact storage
  participant N as Network Matrix
  participant T as Trusted Runtime Authority
  participant E as Execution Core
  participant I as Isolation Fabric

  C->>CP: Run request (NC-01 AuthN/AuthZ)
  CP->>O: Create intent
  O->>PG: Persist intent
  CP->>N: Run request via NC-03 or NC-04
  N->>N: Connection AuthN (mTLS or UDS)
  N->>T: Deliver request
  T->>A: Fetch artifact if needed (NC-05)
  T->>T: Verify signature + policy + profile
  T->>E: Authorize execute
  E->>I: Start rootless OCI
  I-->>E: Outcome
  E-->>N: Result
  N-->>CP: Result
  CP->>PG: Terminal state
  CP->>PG: Audit via Sentinel
```

### 4.4 Denied run (plane allow, Rust deny)

Control flow demonstrates **Python cannot bypass Rust enforcement**:

1. Plane RBAC allows the API call and records an allow *intent*.  
2. Network Matrix delivers the request after connection AuthN.  
3. Trusted Runtime Authority finds signature or policy invalid.  
4. Execution Core never starts OCI.  
5. Plane records terminal deny from node evidence; Sentinel audits.

### 4.5 Audit export (TB-10)

- Sentinel reads audit rows from PostgreSQL.  
- Export channel AuthN/AuthZ per NC-08.  
- Payloads must not contain secret values.  
- MVP exports are **not** claimed tamper-proof.

### 4.6 Recovery / re-enrollment

- Continuity Fabric drives plane-side workflow (Python).  
- Node identity re-establishment uses Network Matrix AuthN and External IdP/KMS material.  
- Interrupted runs are terminalized or require **re-authorization** before any new OCI start.  
- No recovery path grants the agent self-elevation.

---

## 5. Control flows (summary)

| Control flow | Initiator | Decision authority for execute | Fail-closed point |
|--------------|-----------|--------------------------------|-------------------|
| API mutate | Client | Control plane RBAC (plane action only) | NC-01 AuthN/AuthZ |
| Enqueue run | Orchestration Engine | N/A (request only) | Plane RBAC + DB write |
| Admit node RPC | Network Matrix | Connection AuthN | TB-04 failure |
| Authorize execute | Trusted Runtime Authority | **Rust** | Signature/policy/profile gates |
| Start workload | Execution Core → Isolation Fabric | **Rust** | TB-05 profile/runtime checks |
| Recover node | Continuity Fabric | Rust identity + TRA on next execute | Re-AuthN required |

---

## 6. Security enforcement locations (data path view)

| Checkpoint | Component | Language |
|------------|-----------|----------|
| HTTPS edge AuthN/AuthZ | Sovereign Control Plane / Administrative UI | Python |
| Secret-not-in-DB write guards | Plane DB access layer | Python (constrained by `SR-GEN-010`) |
| mTLS / UDS AuthN | NEXUS Network Matrix | Rust (node) + client stack |
| Signature verify | Trusted Runtime Authority | **Rust** |
| Policy validate | Trusted Runtime Authority | **Rust** |
| Isolation allowlist | Prime Isolation Fabric | **Rust** |
| OCI invoke | Prime Isolation Fabric | **Rust** |

All privileged actions that affect isolation boundaries, cryptographic verification outcomes, or permission grants **terminate in Rust enforcement**.

---

## 7. Failure behavior for data/control paths

| Failure | Behavior |
|---------|----------|
| AuthN failure on any NC-* | Deny / drop; fail closed |
| AuthZ failure on mutate or execute | Deny; audit where durable audit is required |
| PostgreSQL unavailable | No false success for durable security writes; fail closed |
| Artifact digest mismatch | Rust deny execute |
| Network partition plane↔node | No speculative local execute of unverified intents; reconcile on reconnect |
| IdP/KMS unavailable | Deny operations requiring authentication or secret material |
| Audit write failure when required | Fail closed for that security action per policy |

---

## 8. Document control

Material changes to NC-* AuthN/AuthZ locations or UDS topology rules require updates to ADR-0002/ADR-0003 and `TRUST_BOUNDARIES.md` in the same change set.
