# SOVEREIGN PRIME NEXUS™ — Deployment Topology

**Status:** Normative deployment topology (documentation phase)  
**Companions:** [REFERENCE_ARCHITECTURE.md](./REFERENCE_ARCHITECTURE.md), [COMPONENT_BOUNDARIES.md](./COMPONENT_BOUNDARIES.md), [DATA_FLOWS.md](./DATA_FLOWS.md), [ADR-0003](../decisions/ADR-0003-python-rust-boundary.md), [ADR-0002](../decisions/ADR-0002-security-boundaries.md)  
**Repository status:** Topologies below are **planned**. No production or local runtime stack is implemented in this repository yet. Diagrams are intent sketches, not evidence of a shipping deployment.

---

## 1. Purpose

Define deployment topology, local development topology, production topology, failure domains in topological terms, and transport rules that keep Unix-domain sockets strictly same-host.

---

## 2. Transport rules (binding)

| Link type | Allowed transport | Authentication | Authorization | Forbidden |
|-----------|-------------------|----------------|---------------|-----------|
| Plane ↔ node on **different hosts** | Mutually authenticated gRPC (protobuf) only | mTLS at NEXUS Network Matrix | TRA for execution-affecting RPCs; plane RBAC to enqueue | UDS; unauthenticated gRPC |
| Plane ↔ node on **same host** | Authenticated UDS **or** mutually authenticated gRPC | UDS peer auth or mTLS | Same as above | Treating UDS as multi-host |
| Client ↔ plane | HTTPS (production profiles require TLS or refuse start) | Session/IdP at plane | Plane RBAC | Anonymous mutate |
| Plane ↔ PostgreSQL | Private SQL; TLS in production profiles | DB credentials from external secret handles | DB roles | Secrets as DB row values |
| Plane/node ↔ artifact storage | Authenticated object API | Storage creds / signed URLs | Storage IAM + publish RBAC | Unsigned trust of blobs without Rust verify |

**Unix-domain sockets are restricted strictly to same-host local IPC and must never be used for multi-host communication.** Misconfiguration fails closed.

---

## 3. Local development topology

**Intent:** Single developer machine (Linux) running plane, PostgreSQL, and one or more node agents without claiming production hardening.

```mermaid
flowchart TB
  subgraph DevHost["Developer Linux host"]
    UI["Administrative UI\n(Python templates)"]
    CP["Sovereign Control Plane\n+ Orchestration + Sentinel + Continuity"]
    PG[("PostgreSQL local")]
    Agent["Rust node agent\nExecution Core + TRA + Isolation Fabric + Network Matrix"]
    OCI["Rootless OCI runtime"]
    UDS{{"Authenticated UDS\nsame-host only"}}
  end

  Art["Artifact storage\n(local dir or minio-class)"]
  IdP["External IdP/KMS\n(dev doubles / mocks only if non-secret)"]

  Browser[Developer browser] -->|HTTPS localhost| UI
  UI --> CP
  CP --> PG
  CP --> Art
  CP --> IdP
  CP --- UDS
  UDS --- Agent
  Agent --> OCI
```

### Local development properties

| Property | Planned value |
|----------|---------------|
| Control plane | One Python process (FastAPI) |
| Admin UI | Server-rendered HTML; **no frontend JS/TS framework required** |
| Node agents | One or more on the same host (UDS) or sibling VMs (mTLS gRPC) |
| PostgreSQL | Local container or service |
| Secrets | Dev secret handles via environment/OS mechanisms—**never** committed fixtures with live secrets |
| Failure behavior | Same fail-closed gates as production; no “dev skip verify” in shared test profiles that claim security coverage |

### Local failure domains

| Domain | Crash | Partition | Recovery |
|--------|-------|-----------|----------|
| Plane process | Restart; reload intents from PostgreSQL | N/A on single host | Continuity restart safety |
| PostgreSQL | Plane fails closed on required writes | N/A | Restore volume / recreate with fixtures (non-secret) |
| Agent | In-flight runs fail closed | UDS down → no execute | Restart agent; re-AuthN |
| OCI runtime | Start refused | N/A | Fix runtime; do not weaken allowlist |

---

## 4. Production topology (MVP target)

**Intent:** Self-hosted single logical control plane, one PostgreSQL deployment (or operator-managed HA pair), multiple Linux execution nodes. Active-active multi-region plane HA is **out of MVP**.

```mermaid
flowchart TB
  subgraph Operators["Operators / Publishers / Auditors"]
    Browser[Browsers]
  end

  subgraph PlaneZone["Control-plane zone"]
    UI["Administrative UI"]
    CP["Sovereign Control Plane"]
    Orch["Prime Orchestration Engine"]
    Sent["Sentinel Intelligence Layer"]
    Cont["Continuity and Resilience Fabric"]
    PG[("PostgreSQL")]
  end

  subgraph StorageZone["Storage / identity zone"]
    Art["Artifact storage"]
    IdP["External identity and key-management providers"]
  end

  subgraph NodeA["Execution node A"]
    NA["Rust agent stack"]
    OCIA["Rootless OCI"]
  end

  subgraph NodeB["Execution node B"]
    NB["Rust agent stack"]
    OCIB["Rootless OCI"]
  end

  Browser -->|NC-01 HTTPS AuthN/AuthZ| UI
  UI --> CP
  CP --> Orch
  CP --> Sent
  CP --> Cont
  CP -->|NC-02| PG
  CP -->|NC-05| Art
  CP -->|NC-06/NC-07| IdP
  CP -->|NC-03 mTLS gRPC| NA
  CP -->|NC-03 mTLS gRPC| NB
  NA --> OCIA
  NB --> OCIB
  Sent -->|NC-08 audit export| SIEM[SIEM / files]
```

### Production properties

| Property | Planned value |
|----------|---------------|
| Plane | Single logical FastAPI control plane |
| UI | Server-rendered Python templates; no SPA framework required |
| Nodes | Multiple Linux x86_64 hosts with Rust agents |
| Plane↔node | Mutually authenticated gRPC for remote nodes |
| Same-host colocated agent (optional) | Authenticated UDS or mTLS gRPC |
| Artifacts | Signed modules and signed platform packages (planned pipeline) |
| Audit | Durable PostgreSQL (and optional export)—**not** tamper-proof unless WORM added later |
| Attestation | **Not** claimed |

### Production failure domains

| Failure domain | Fail closed | Partition behavior | Crash behavior | Recovery |
|----------------|-------------|--------------------|----------------|----------|
| FD-PLANE | Deny unauthenticated/unauthorized mutate; refuse start without TLS in production profile | Stop new remote runs; no offline allow | Restart from systemd/orchestrator; reconcile from PostgreSQL | Continuity Fabric + runbooks |
| FD-DB | Required durable writes fail closed | Avoid split-brain writes; operator-managed PG HA if used | Restore from backup (`SR-DL-001`) | Tested restore drill before production claims |
| FD-NET | mTLS failure drops node link | Node denies execute without validated material | Reconnect with mutual auth | Continuity re-enroll if identity lost |
| FD-NODE | Gate failures deny OCI | Isolated node does not trust unverified requests | Agent restart; terminal-fail in-flight | Drain/cordon; re-enroll |
| FD-ISO | Bad profile/runtime deny | Local only | Mark run failed | Do not broaden allowlist |
| FD-ARTIFACT | Digest mismatch deny | Nodes cannot fetch → deny | Retry fetch; never skip verify | Re-publish signed artifacts |
| FD-IDP | Auth failures deny | Login/secret ops denied | Fail closed | Provider runbooks; rotate handles—not DB secrets |

---

## 5. Colocated same-host production variant

When an operator runs a node agent on the control-plane host:

- Authenticated **UDS** is permitted **only** for that same-host pair.  
- Remote nodes in the same deployment still require mTLS gRPC.  
- Configuration that exposes UDS semantics across hosts must fail closed.  

```mermaid
flowchart LR
  CP[Control plane] -->|authenticated UDS same-host| LocalAgent[Local Rust agent]
  CP -->|mTLS gRPC| RemoteAgent[Remote Rust agent]
```

---

## 6. Component placement by topology

| Component | Local dev | Production |
|-----------|-----------|------------|
| Sovereign Execution Core | Dev host agent | Each execution node |
| Prime Isolation Fabric | Dev host agent | Each execution node |
| NEXUS Network Matrix | UDS server and/or gRPC | gRPC on nodes; optional UDS if colocated |
| Trusted Runtime Authority | Dev host agent | Each execution node |
| Sovereign Control Plane | Dev host | Plane zone |
| Prime Orchestration Engine | Dev host | Plane zone |
| Sentinel Intelligence Layer | Dev host | Plane zone |
| Continuity and Resilience Fabric | Dev host | Plane zone |
| Administrative UI | Dev host | Plane zone |
| PostgreSQL | Local | DB tier |
| Artifact storage | Local/minio-class | Object storage |
| Execution nodes | Dev host / VMs | Fleet of Linux nodes |
| External identity and key-management providers | Dev doubles without live secrets in repo | Organizational IdP/KMS |

---

## 7. Security enforcement locations by topology

| Enforcement | Local | Production |
|-------------|-------|------------|
| HTTPS AuthN/AuthZ | Plane edge | Plane edge (TB-01/TB-08) |
| DB AuthN/AuthZ | Local PG roles | Private PG + TLS (TB-03) |
| Plane↔node AuthN | UDS or mTLS | mTLS remote; UDS same-host only (TB-04) |
| Execute AuthZ / verify | Rust TRA | Rust TRA (TB-02) |
| Isolation | Rust Isolation Fabric | Rust Isolation Fabric (TB-05) |

**All privileged actions terminate in Rust enforcement** in every topology. Python cannot bypass Rust enforcement.

---

## 8. Document control

Topology changes that weaken TB-04 (for example, remote UDS) are forbidden without a security ADR that updates ADR-0002, the threat model, and this document together.
