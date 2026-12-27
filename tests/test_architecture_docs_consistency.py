"""Structural and contract checks for SOVEREIGN PRIME NEXUS™ architecture docs.

Uses the Python standard library only—no third-party runtime dependencies.
Validates reference architecture consistency during the documentation phase
(runtime components are not yet present).
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import ClassVar

REPO_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_ARCHITECTURE_DOCS = (
    REPO_ROOT / "docs" / "architecture" / "REFERENCE_ARCHITECTURE.md",
    REPO_ROOT / "docs" / "architecture" / "COMPONENT_BOUNDARIES.md",
    REPO_ROOT / "docs" / "architecture" / "DATA_FLOWS.md",
    REPO_ROOT / "docs" / "architecture" / "DEPLOYMENT_TOPOLOGY.md",
    REPO_ROOT / "docs" / "decisions" / "ADR-0003-python-rust-boundary.md",
)

REFERENCE_ARCHITECTURE = REQUIRED_ARCHITECTURE_DOCS[0]
COMPONENT_BOUNDARIES = REQUIRED_ARCHITECTURE_DOCS[1]
DATA_FLOWS = REQUIRED_ARCHITECTURE_DOCS[2]
DEPLOYMENT_TOPOLOGY = REQUIRED_ARCHITECTURE_DOCS[3]
ADR_0003 = REQUIRED_ARCHITECTURE_DOCS[4]

TRUST_BOUNDARIES = REPO_ROOT / "docs" / "security" / "TRUST_BOUNDARIES.md"
ADR_0001 = REPO_ROOT / "docs" / "decisions" / "ADR-0001-product-boundary.md"
ADR_0002 = REPO_ROOT / "docs" / "decisions" / "ADR-0002-security-boundaries.md"

REQUIRED_COMPONENTS: tuple[tuple[str, str], ...] = (
    ("Sovereign Execution Core", "Rust"),
    ("Prime Isolation Fabric", "Rust"),
    ("NEXUS Network Matrix", "Rust"),
    ("Trusted Runtime Authority", "Rust"),
    ("Sovereign Control Plane", "Python"),
    ("Prime Orchestration Engine", "Python"),
    ("Sentinel Intelligence Layer", "Python"),
    ("Continuity and Resilience Fabric", "Python"),
    ("Administrative UI", "Python"),
    ("PostgreSQL", "PostgreSQL"),
    ("Artifact storage", "External"),
    ("Execution nodes", "Rust"),
    ("External identity and key-management providers", "External"),
)

REQUIRED_TOPICS: tuple[str, ...] = (
    "Component boundaries",
    "Data flows",
    "Control flows",
    "Trust boundaries",
    "Failure domains",
    "Deployment topology",
    "Local development topology",
    "Production topology",
    "Python/Rust ownership",
    "API and IPC boundaries",
    "Storage ownership",
    "Security enforcement locations",
)

TRUST_BOUNDARY_IDS: tuple[str, ...] = tuple(f"TB-{i:02d}" for i in range(1, 11))

MERMAID_DIAGRAM_TYPES = (
    "flowchart",
    "graph",
    "sequenceDiagram",
    "classDiagram",
    "stateDiagram",
    "stateDiagram-v2",
    "erDiagram",
    "journey",
    "gantt",
    "pie",
    "mindmap",
    "timeline",
    "quadrantChart",
    "C4Context",
    "C4Container",
    "C4Component",
)

FALSE_COMPLETE_PATTERNS = (
    re.compile(
        r"(?i)\b(is\s+fully\s+implemented|already\s+implemented|"
        r"currently\s+ships|production[- ]ready\s+today)\b"
    ),
    re.compile(
        r"(?i)\b(hardware[- ]backed\s+attestation\s+is\s+"
        r"(available|implemented|supported))\b"
    ),
    re.compile(
        r"(?i)\b(tamper[- ]proof\s+(audit\s+)?log(ging)?\s+is\s+"
        r"(available|implemented|supported))\b"
    ),
)

NO_SECRETS_IN_DB_RE = re.compile(
    r"(?i)never\s+place\s+secrets\s+in\s+source\s+code,\s+manifests,\s+"
    r"logs,\s+test\s+fixtures,\s+or\s+database\s+records"
)

PYTHON_CANNOT_BYPASS_RE = re.compile(
    r"(?i)Python\s+cannot\s+bypass\s+Rust\s+enforcement"
)

PRIVILEGED_TERMINATE_RUST_RE = re.compile(
    r"(?i)All\s+privileged\s+actions\s+terminate\s+in\s+Rust\s+enforcement"
)

NO_FRONTEND_FRAMEWORK_RE = re.compile(
    r"(?i)(does\s+not\s+require\s+a\s+frontend\s+framework|"
    r"no\s+(JS|JavaScript|TypeScript|TS|Node\.?js)?/?\s*"
    r"(SPA|frontend)\s+framework\s+required|"
    r"no\s+frontend\s+JS/TS\s+framework\s+required|"
    r"server-rendered\s+HTML\s+with\s+Python\s+templates)"
)

UDS_SAME_HOST_RE = re.compile(
    r"(?i)Unix-domain\s+sockets?.*same-host|same-host.*Unix-domain|"
    r"authenticated\s+Unix-domain\s+sockets?.*same-host|"
    r"UDS.*same-host\s+local\s+IPC\s+only|"
    r"same-host\s+local\s+IPC\s+only"
)

UDS_NEVER_MULTI_HOST_RE = re.compile(
    r"(?i)(never\s+(be\s+used\s+for\s+)?multi-host|"
    r"never\s+multi-host|"
    r"must\s+never\s+be\s+used\s+for\s+multi-host|"
    r"never\s+as\s+a\s+multi-host|"
    r"strictly\s+to\s+same-host)"
)

OWNERSHIP_AMBIGUITY_RE = re.compile(
    r"(?i)primary\s+ownership\s*[:|].{0,40}\b(TBD|TODO|ambiguous|either\s+language)\b"
)

FAILURE_BEHAVIOR_TERMS: tuple[str, ...] = (
    "fail closed",
    "partition",
    "crash",
    "recovery",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _runtime_trees_present() -> bool:
    """Return True only if substantial runtime implementation trees exist."""
    candidates = (
        REPO_ROOT / "control-plane",
        REPO_ROOT / "control_plane",
        REPO_ROOT / "python",
        REPO_ROOT / "agent",
        REPO_ROOT / "node-agent",
        REPO_ROOT / "crates",
        REPO_ROOT / "rust",
        REPO_ROOT / "services",
    )
    return any(path.is_dir() and any(path.iterdir()) for path in candidates)


def _extract_mermaid_blocks(text: str) -> list[str]:
    """Return inner contents of fenced ```mermaid blocks."""
    blocks: list[str] = []
    pattern = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
    for match in pattern.finditer(text):
        blocks.append(match.group(1).strip())
    return blocks


def _mermaid_diagram_type(block: str) -> str | None:
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("%%"):
            continue
        for diagram_type in MERMAID_DIAGRAM_TYPES:
            if stripped.startswith(diagram_type):
                return diagram_type
        return None
    return None


def _component_ownership_from_reference(text: str) -> dict[str, str]:
    """Parse the component catalog table in REFERENCE_ARCHITECTURE.md."""
    ownership: dict[str, str] = {}
    # Rows like: | 1 | **Sovereign Execution Core** | Rust | ...
    row_re = re.compile(
        r"^\|\s*\d+\s*\|\s*\*\*(?P<name>[^*]+)\*\*\s*\|\s*(?P<owner>[^|]+)\|",
        re.MULTILINE,
    )
    for match in row_re.finditer(text):
        ownership[match.group("name").strip()] = match.group("owner").strip()
    return ownership


def _component_ownership_from_adr(text: str) -> dict[str, str]:
    """Parse the ownership table in ADR-0003."""
    ownership: dict[str, str] = {}
    row_re = re.compile(
        r"^\|\s*(?P<name>Sovereign Execution Core|Prime Isolation Fabric|"
        r"NEXUS Network Matrix|Trusted Runtime Authority|"
        r"Sovereign Control Plane|Prime Orchestration Engine|"
        r"Sentinel Intelligence Layer|Continuity and Resilience Fabric|"
        r"Administrative UI|PostgreSQL|Artifact storage|Execution nodes|"
        r"External identity and key-management providers)\s*\|\s*"
        r"(?P<owner>[^|]+)\|",
        re.MULTILINE,
    )
    for match in row_re.finditer(text):
        owner = match.group("owner").strip()
        # ADR may add parenthetical notes; primary token is first word family.
        ownership[match.group("name").strip()] = owner
    return ownership


def _primary_owner_token(owner_cell: str) -> str:
    """Normalize an ownership cell to a primary owner label."""
    cell = owner_cell.strip()
    if re.match(r"(?i)^Rust\b", cell):
        return "Rust"
    if re.match(r"(?i)^Python\b", cell):
        return "Python"
    if re.match(r"(?i)^PostgreSQL\b", cell):
        return "PostgreSQL"
    if re.match(r"(?i)^External\b", cell):
        return "External"
    return cell


class ArchitectureDocsExistenceTests(unittest.TestCase):
    def test_all_five_required_documents_exist(self) -> None:
        missing = [
            str(path.relative_to(REPO_ROOT))
            for path in REQUIRED_ARCHITECTURE_DOCS
            if not path.is_file()
        ]
        self.assertEqual(
            missing,
            [],
            f"Missing required architecture docs: {missing}",
        )


class ArchitectureCrossConsistencyTests(unittest.TestCase):
    ref: ClassVar[str]
    boundaries: ClassVar[str]
    flows: ClassVar[str]
    topology: ClassVar[str]
    adr: ClassVar[str]
    all_arch: ClassVar[str]
    trust: ClassVar[str]
    adr0001: ClassVar[str]
    adr0002: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.ref = _read(REFERENCE_ARCHITECTURE)
        cls.boundaries = _read(COMPONENT_BOUNDARIES)
        cls.flows = _read(DATA_FLOWS)
        cls.topology = _read(DEPLOYMENT_TOPOLOGY)
        cls.adr = _read(ADR_0003)
        cls.all_arch = (
            f"{cls.ref}\n{cls.boundaries}\n{cls.flows}\n{cls.topology}\n{cls.adr}"
        )
        cls.trust = _read(TRUST_BOUNDARIES) if TRUST_BOUNDARIES.is_file() else ""
        cls.adr0001 = _read(ADR_0001) if ADR_0001.is_file() else ""
        cls.adr0002 = _read(ADR_0002) if ADR_0002.is_file() else ""

    def test_documents_cross_link_each_other(self) -> None:
        self.assertIn("COMPONENT_BOUNDARIES.md", self.ref)
        self.assertIn("DATA_FLOWS.md", self.ref)
        self.assertIn("DEPLOYMENT_TOPOLOGY.md", self.ref)
        self.assertIn("ADR-0003", self.ref)
        self.assertIn("REFERENCE_ARCHITECTURE.md", self.boundaries)
        self.assertIn("REFERENCE_ARCHITECTURE.md", self.flows)
        self.assertIn("REFERENCE_ARCHITECTURE.md", self.topology)
        self.assertIn("REFERENCE_ARCHITECTURE.md", self.adr)

    def test_references_existing_tb_ids(self) -> None:
        for tb_id in TRUST_BOUNDARY_IDS:
            with self.subTest(tb=tb_id):
                self.assertIn(
                    tb_id,
                    self.ref,
                    f"REFERENCE_ARCHITECTURE.md must reference {tb_id}",
                )
                self.assertIn(
                    tb_id,
                    self.trust,
                    f"Existing TRUST_BOUNDARIES.md must define {tb_id}",
                )

    def test_references_existing_adrs(self) -> None:
        self.assertIn("ADR-0001", self.ref)
        self.assertIn("ADR-0002", self.ref)
        self.assertIn("ADR-0002", self.adr)
        self.assertIn("ADR-0001", self.adr)
        self.assertTrue(ADR_0001.is_file())
        self.assertTrue(ADR_0002.is_file())

    def test_adr_0003_status_accepted(self) -> None:
        self.assertRegex(self.adr, r"(?i)Status:\*?\*?\s*Accepted")

    def test_twelve_architectural_topics_documented(self) -> None:
        self.assertEqual(len(REQUIRED_TOPICS), 12)
        for topic in REQUIRED_TOPICS:
            with self.subTest(topic=topic):
                self.assertTrue(
                    re.search(re.escape(topic), self.all_arch, re.IGNORECASE),
                    f"Architecture docs must cover topic: {topic}",
                )

    def test_reference_lists_all_twelve_topics(self) -> None:
        for topic in REQUIRED_TOPICS:
            with self.subTest(topic=topic):
                self.assertTrue(
                    re.search(re.escape(topic), self.ref, re.IGNORECASE),
                    f"REFERENCE_ARCHITECTURE.md must list topic: {topic}",
                )


class ComponentOwnershipTests(unittest.TestCase):
    ref: ClassVar[str]
    boundaries: ClassVar[str]
    adr: ClassVar[str]
    ref_owners: ClassVar[dict[str, str]]
    adr_owners: ClassVar[dict[str, str]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.ref = _read(REFERENCE_ARCHITECTURE)
        cls.boundaries = _read(COMPONENT_BOUNDARIES)
        cls.adr = _read(ADR_0003)
        cls.ref_owners = _component_ownership_from_reference(cls.ref)
        cls.adr_owners = _component_ownership_from_adr(cls.adr)

    def test_exactly_thirteen_required_components(self) -> None:
        self.assertEqual(len(REQUIRED_COMPONENTS), 13)

    def test_each_component_named_in_boundaries_and_reference(self) -> None:
        for name, _owner in REQUIRED_COMPONENTS:
            with self.subTest(component=name):
                self.assertIn(name, self.ref)
                self.assertIn(name, self.boundaries)
                self.assertIn(name, self.adr)

    def test_reference_catalog_has_unambiguous_single_ownership(self) -> None:
        for name, expected_owner in REQUIRED_COMPONENTS:
            with self.subTest(component=name):
                self.assertIn(
                    name,
                    self.ref_owners,
                    f"REFERENCE_ARCHITECTURE catalog missing {name}",
                )
                actual = _primary_owner_token(self.ref_owners[name])
                self.assertEqual(
                    actual,
                    expected_owner,
                    f"{name} ownership in reference catalog must be "
                    f"{expected_owner}, found {self.ref_owners[name]!r}",
                )

    def test_adr_ownership_matches_reference_primary_owners(self) -> None:
        for name, expected_owner in REQUIRED_COMPONENTS:
            with self.subTest(component=name):
                self.assertIn(name, self.adr_owners)
                actual = _primary_owner_token(self.adr_owners[name])
                self.assertEqual(
                    actual,
                    expected_owner,
                    f"ADR-0003 ownership for {name} must start with "
                    f"{expected_owner}, found {self.adr_owners[name]!r}",
                )

    def test_boundaries_declare_primary_ownership_per_component(self) -> None:
        for name, expected_owner in REQUIRED_COMPONENTS:
            with self.subTest(component=name):
                # Each component section should include Primary ownership | <owner>
                pattern = re.compile(
                    re.escape(name)
                    + r".{0,800}?\*\*Primary ownership\*\*\s*\|\s*"
                    + re.escape(expected_owner)
                    + r"\b",
                    re.DOTALL | re.IGNORECASE,
                )
                self.assertRegex(
                    self.boundaries,
                    pattern,
                    f"COMPONENT_BOUNDARIES.md must declare Primary ownership "
                    f"{expected_owner} for {name}",
                )

    def test_no_ambiguous_ownership_language(self) -> None:
        match = OWNERSHIP_AMBIGUITY_RE.search(self.ref + "\n" + self.boundaries)
        self.assertIsNone(
            match,
            f"Ambiguous ownership language found: {match.group(0) if match else ''}",
        )

    def test_component_sections_define_responsibilities_and_interfaces(self) -> None:
        for name, _owner in REQUIRED_COMPONENTS:
            with self.subTest(component=name):
                # Locate a heading containing the component name, then require
                # Responsibilities and Interfaces nearby.
                heading = re.search(
                    r"^#{2,4}\s+.*?" + re.escape(name),
                    self.boundaries,
                    re.MULTILINE,
                )
                self.assertIsNotNone(
                    heading,
                    f"COMPONENT_BOUNDARIES.md needs a heading for {name}",
                )
                assert heading is not None
                start = heading.start()
                window = self.boundaries[start : start + 2500]
                self.assertRegex(window, r"(?i)Responsibilities")
                self.assertRegex(window, r"(?i)Interfaces")


class PrivilegeAndSecurityContractTests(unittest.TestCase):
    ref: ClassVar[str]
    boundaries: ClassVar[str]
    flows: ClassVar[str]
    topology: ClassVar[str]
    adr: ClassVar[str]
    all_arch: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.ref = _read(REFERENCE_ARCHITECTURE)
        cls.boundaries = _read(COMPONENT_BOUNDARIES)
        cls.flows = _read(DATA_FLOWS)
        cls.topology = _read(DEPLOYMENT_TOPOLOGY)
        cls.adr = _read(ADR_0003)
        cls.all_arch = (
            f"{cls.ref}\n{cls.boundaries}\n{cls.flows}\n{cls.topology}\n{cls.adr}"
        )

    def test_privileged_actions_terminate_in_rust(self) -> None:
        for doc_name, text in (
            ("REFERENCE_ARCHITECTURE.md", self.ref),
            ("COMPONENT_BOUNDARIES.md", self.boundaries),
            ("ADR-0003-python-rust-boundary.md", self.adr),
        ):
            with self.subTest(doc=doc_name):
                self.assertRegex(
                    text,
                    PRIVILEGED_TERMINATE_RUST_RE,
                    f"{doc_name} must state that all privileged actions "
                    "terminate in Rust enforcement",
                )

    def test_python_cannot_bypass_rust_enforcement(self) -> None:
        for doc_name, text in (
            ("REFERENCE_ARCHITECTURE.md", self.ref),
            ("COMPONENT_BOUNDARIES.md", self.boundaries),
            ("DATA_FLOWS.md", self.flows),
            ("DEPLOYMENT_TOPOLOGY.md", self.topology),
            ("ADR-0003-python-rust-boundary.md", self.adr),
        ):
            with self.subTest(doc=doc_name):
                self.assertRegex(
                    text,
                    PYTHON_CANNOT_BYPASS_RE,
                    f"{doc_name} must state Python cannot bypass Rust enforcement",
                )

    def test_rust_owns_enforcement_components(self) -> None:
        rust_components = [
            name
            for name, owner in REQUIRED_COMPONENTS
            if owner == "Rust"
            and name
            in {
                "Sovereign Execution Core",
                "Prime Isolation Fabric",
                "Trusted Runtime Authority",
                "NEXUS Network Matrix",
            }
        ]
        self.assertEqual(len(rust_components), 4)
        for name in rust_components:
            with self.subTest(component=name):
                self.assertIn(name, self.boundaries)

    def test_no_secrets_in_database_records_rule(self) -> None:
        for doc_name, text in (
            ("REFERENCE_ARCHITECTURE.md", self.ref),
            ("DATA_FLOWS.md", self.flows),
            ("ADR-0003-python-rust-boundary.md", self.adr),
        ):
            with self.subTest(doc=doc_name):
                self.assertRegex(
                    text,
                    NO_SECRETS_IN_DB_RE,
                    f"{doc_name} must uphold no-secrets-in-database-records",
                )

    def test_architecture_does_not_require_frontend_framework(self) -> None:
        self.assertRegex(
            self.all_arch,
            NO_FRONTEND_FRAMEWORK_RE,
            "Architecture must state that no frontend framework is required "
            "and/or that Admin UI is server-rendered HTML with Python templates",
        )
        # Explicit negative: must not mandate React/Vue/Angular/Next as required
        forbidden_requirement = re.compile(
            r"(?i)requires?\s+(a\s+)?(React|Vue|Angular|Next\.js|Node\.js)\s+"
            r"(SPA|frontend|framework)"
        )
        self.assertIsNone(
            forbidden_requirement.search(self.all_arch),
            "Architecture must not require a JS/TS frontend framework",
        )
        self.assertRegex(
            self.adr,
            r"(?i)server-rendered\s+HTML\s+with\s+Python\s+templates",
        )


class NetworkAuthLocationsTests(unittest.TestCase):
    flows: ClassVar[str]
    ref: ClassVar[str]
    topology: ClassVar[str]
    all_text: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.flows = _read(DATA_FLOWS)
        cls.ref = _read(REFERENCE_ARCHITECTURE)
        cls.topology = _read(DEPLOYMENT_TOPOLOGY)
        cls.all_text = f"{cls.flows}\n{cls.ref}\n{cls.topology}"

    def test_every_network_connection_has_authn_and_authz_locations(self) -> None:
        # DATA_FLOWS defines NC-01..NC-09 with both columns populated.
        nc_ids = re.findall(r"\bNC-(\d{2})\b", self.flows)
        self.assertGreaterEqual(
            len(set(nc_ids)),
            8,
            f"Expected a full network connection catalog; found NC ids {sorted(set(nc_ids))}",
        )
        # Table header must include both locations
        self.assertRegex(
            self.flows,
            r"(?i)Authentication location.*Authorization location|"
            r"Authorization location.*Authentication location",
        )
        for nc in sorted(set(nc_ids)):
            with self.subTest(connection=f"NC-{nc}"):
                # Each NC row should appear with AuthN/AuthZ language nearby
                row = re.search(
                    rf"\|\s*NC-{nc}\s*\|(?P<body>.*?)\n",
                    self.flows,
                )
                self.assertIsNotNone(row, f"NC-{nc} row missing in DATA_FLOWS.md")
                assert row is not None
                cells = [c.strip() for c in row.group("body").split("|")]
                # Expect enough columns that AuthN and AuthZ cells are non-empty
                non_empty = [c for c in cells if c and c != "---"]
                self.assertGreaterEqual(
                    len(non_empty),
                    5,
                    f"NC-{nc} must include transport, AuthN, AuthZ, topology cells; "
                    f"got {cells!r}",
                )

    def test_reference_api_ipc_table_has_auth_locations(self) -> None:
        self.assertRegex(
            self.ref,
            r"(?i)Authentication location",
        )
        self.assertRegex(
            self.ref,
            r"(?i)Authorization location",
        )

    def test_uds_same_host_only_never_multi_host(self) -> None:
        self.assertRegex(self.all_text, UDS_SAME_HOST_RE)
        self.assertRegex(self.all_text, UDS_NEVER_MULTI_HOST_RE)
        self.assertRegex(
            self.all_text,
            r"(?i)mutually authenticated\s+gRPC|gRPC.*mutual",
        )

    def test_remote_requires_mtls_grpc(self) -> None:
        self.assertRegex(
            self.topology,
            r"(?i)different hosts.*mutually authenticated gRPC|"
            r"mTLS gRPC for remote|Mutually authenticated gRPC for remote",
        )


class FailureDomainTests(unittest.TestCase):
    ref: ClassVar[str]
    topology: ClassVar[str]
    flows: ClassVar[str]
    boundaries: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.ref = _read(REFERENCE_ARCHITECTURE)
        cls.topology = _read(DEPLOYMENT_TOPOLOGY)
        cls.flows = _read(DATA_FLOWS)
        cls.boundaries = _read(COMPONENT_BOUNDARIES)

    def test_failure_domains_section_present(self) -> None:
        self.assertRegex(self.ref, r"(?im)^## .*\bFailure domains\b")
        self.assertRegex(
            self.topology,
            r"(?i)failure domains",
        )

    def test_failure_behavior_terms_for_major_domains(self) -> None:
        combined = self.ref + "\n" + self.topology + "\n" + self.flows
        for term in FAILURE_BEHAVIOR_TERMS:
            with self.subTest(term=term):
                self.assertRegex(
                    combined,
                    re.compile(re.escape(term), re.IGNORECASE),
                    f"Failure behavior must document: {term}",
                )
        for domain in (
            "FD-PLANE",
            "FD-DB",
            "FD-NET",
            "FD-NODE",
            "FD-ISO",
            "FD-ARTIFACT",
            "FD-IDP",
        ):
            with self.subTest(domain=domain):
                self.assertIn(
                    domain,
                    self.ref + self.topology,
                    f"Major failure domain {domain} must be documented",
                )

    def test_each_component_documents_failure_behavior(self) -> None:
        for name, _owner in REQUIRED_COMPONENTS:
            with self.subTest(component=name):
                heading = re.search(
                    r"^#{2,4}\s+.*?" + re.escape(name),
                    self.boundaries,
                    re.MULTILINE,
                )
                self.assertIsNotNone(heading)
                assert heading is not None
                window = self.boundaries[heading.start() : heading.start() + 3000]
                self.assertRegex(
                    window,
                    r"(?i)Failure behavior",
                    f"{name} must document failure behavior",
                )


class MermaidDiagramTests(unittest.TestCase):
    docs: ClassVar[dict[str, str]]
    all_blocks: ClassVar[list[tuple[str, str]]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.docs = {path.name: _read(path) for path in REQUIRED_ARCHITECTURE_DOCS}
        blocks: list[tuple[str, str]] = []
        for name, text in cls.docs.items():
            for block in _extract_mermaid_blocks(text):
                blocks.append((name, block))
        cls.all_blocks = blocks

    def test_mermaid_diagrams_present(self) -> None:
        self.assertGreaterEqual(
            len(self.all_blocks),
            4,
            "Expected Mermaid diagrams across architecture docs",
        )
        # Core narrative docs should include diagrams
        for required_doc in (
            "REFERENCE_ARCHITECTURE.md",
            "COMPONENT_BOUNDARIES.md",
            "DATA_FLOWS.md",
            "DEPLOYMENT_TOPOLOGY.md",
        ):
            with self.subTest(doc=required_doc):
                blocks = _extract_mermaid_blocks(self.docs[required_doc])
                self.assertGreaterEqual(
                    len(blocks),
                    1,
                    f"{required_doc} must include at least one Mermaid diagram",
                )

    def test_mermaid_fences_balanced_and_types_valid(self) -> None:
        for path in REQUIRED_ARCHITECTURE_DOCS:
            text = _read(path)
            opens = len(re.findall(r"(?m)^```mermaid\s*$", text))
            # Count closing fences that follow mermaid opens approximately by
            # ensuring extract equals open count and no orphan opens.
            blocks = _extract_mermaid_blocks(text)
            with self.subTest(doc=path.name, aspect="balanced"):
                self.assertEqual(
                    opens,
                    len(blocks),
                    f"{path.name}: mermaid fence open count {opens} != "
                    f"parsed blocks {len(blocks)} (unbalanced fences?)",
                )
            for index, block in enumerate(blocks):
                with self.subTest(doc=path.name, block=index):
                    diagram_type = _mermaid_diagram_type(block)
                    self.assertIsNotNone(
                        diagram_type,
                        f"{path.name} mermaid block {index} lacks a valid "
                        f"diagram type; head={block[:80]!r}",
                    )
                    self.assertTrue(
                        block.strip(),
                        f"{path.name} mermaid block {index} is empty",
                    )


class HonestyAndInventoryTests(unittest.TestCase):
    runtime_present: ClassVar[bool]

    @classmethod
    def setUpClass(cls) -> None:
        cls.runtime_present = _runtime_trees_present()

    def test_no_unimplemented_capability_claimed_as_shipped(self) -> None:
        if self.runtime_present:
            self.skipTest("Runtime trees detected; completion-claim heuristics relaxed")
        for path in REQUIRED_ARCHITECTURE_DOCS:
            text = _read(path)
            for pattern in FALSE_COMPLETE_PATTERNS:
                with self.subTest(doc=path.name, pattern=pattern.pattern):
                    match = pattern.search(text)
                    self.assertIsNone(
                        match,
                        f"{path.name} contains disallowed completion claim: "
                        f"{match.group(0) if match else ''}",
                    )
            self.assertGreaterEqual(
                len(re.findall(r"(?i)\b[Pp]lanned\b", text)),
                2,
                f"{path.name} should mark capabilities as Planned while "
                "runtime is absent",
            )
            self.assertTrue(
                re.search(
                    r"(?i)not (yet )?implemented|not present|planned",
                    text,
                ),
                f"{path.name} must acknowledge unimplemented/planned status",
            )

    def test_attestation_and_tamper_proof_not_claimed_as_provided(self) -> None:
        for path in REQUIRED_ARCHITECTURE_DOCS:
            text = _read(path)
            with self.subTest(doc=path.name):
                self.assertFalse(
                    re.search(
                        r"(?i)provides\s+hardware[- ]backed\s+attestation|"
                        r"includes\s+tamper[- ]proof\s+logging",
                        text,
                    ),
                    f"{path.name} must not claim attestation/tamper-proof "
                    "logging as provided",
                )


class TopologyCoverageTests(unittest.TestCase):
    topology: ClassVar[str]
    ref: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.topology = _read(DEPLOYMENT_TOPOLOGY)
        cls.ref = _read(REFERENCE_ARCHITECTURE)

    def test_local_and_production_topologies_documented(self) -> None:
        self.assertRegex(
            self.topology,
            r"(?im)^## .*\bLocal development topology\b",
        )
        self.assertRegex(
            self.topology,
            r"(?im)^## .*\bProduction topology\b",
        )
        self.assertRegex(self.ref, r"(?i)Local development")
        self.assertRegex(self.ref, r"(?i)Production")


if __name__ == "__main__":
    unittest.main()
