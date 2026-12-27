"""Structural and contract checks for SOVEREIGN PRIME NEXUS™ security documents.

Uses the Python standard library only—no third-party dependencies.
Validates threat-model structure, acceptance criteria, and standing-contract
security assertions during the documentation phase (runtime not yet present).
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import ClassVar

REPO_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_SECURITY_DOCS = (
    REPO_ROOT / "docs" / "security" / "THREAT_MODEL.md",
    REPO_ROOT / "docs" / "security" / "SECURITY_REQUIREMENTS.md",
    REPO_ROOT / "docs" / "security" / "TRUST_BOUNDARIES.md",
    REPO_ROOT / "docs" / "decisions" / "ADR-0002-security-boundaries.md",
)

THREAT_MODEL = REQUIRED_SECURITY_DOCS[0]
SECURITY_REQUIREMENTS = REQUIRED_SECURITY_DOCS[1]
TRUST_BOUNDARIES = REQUIRED_SECURITY_DOCS[2]
ADR_0002 = REQUIRED_SECURITY_DOCS[3]

REQUIRED_THREAT_FIELDS = (
    "Threat identifier",
    "Affected asset",
    "Attacker capability",
    "Attack precondition",
    "Impact",
    "Likelihood",
    "Risk rating",
    "Preventive control",
    "Detective control",
    "Recovery control",
    "Residual risk",
    "Verification method",
)

REQUIRED_THREAT_CATEGORIES = (
    ("Control-plane threats", ("TM-CP-",)),
    ("Node-agent threats", ("TM-NA-",)),
    ("Module-supply-chain threats", ("TM-MS-",)),
    ("Identity and credential threats", ("TM-ID-",)),
    ("Network threats", ("TM-NW-",)),
    ("Isolation-boundary threats", ("TM-IB-",)),
    ("Insider threats", ("TM-IN-",)),
    ("Denial-of-service risks", ("TM-DS-",)),
    ("Data-loss risks", ("TM-DL-",)),
    ("Update and rollback risks", ("TM-UR-",)),
    ("Logging and evidence risks", ("TM-LE-",)),
)

# Headings that introduce threat records: #### TM-XX-NNN —
THREAT_HEADING_RE = re.compile(r"(?m)^####\s+(TM-[A-Z]+-\d+)\s+[—\-]\s+.+$")

FIELD_LINE_RE = re.compile(
    r"(?m)^-\s+\*\*(?P<field>"
    + "|".join(re.escape(f) for f in REQUIRED_THREAT_FIELDS)
    + r"):\*\*\s+(?P<value>.+)$"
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


def _parse_threats(threat_model_text: str) -> dict[str, dict[str, str]]:
    """Parse threat records keyed by threat ID with their twelve fields."""
    headings = list(THREAT_HEADING_RE.finditer(threat_model_text))
    threats: dict[str, dict[str, str]] = {}
    for index, match in enumerate(headings):
        threat_id = match.group(1)
        start = match.end()
        end = (
            headings[index + 1].start()
            if index + 1 < len(headings)
            else len(threat_model_text)
        )
        # Stop at the next major section if it appears before the next threat
        # (e.g. "## 8." matrix) — headings already bound the window.
        block = threat_model_text[start:end]
        fields: dict[str, str] = {}
        for field_match in FIELD_LINE_RE.finditer(block):
            fields[field_match.group("field")] = field_match.group("value").strip()
        threats[threat_id] = fields
    return threats


class SecurityDocsExistenceTests(unittest.TestCase):
    def test_required_security_documents_exist(self) -> None:
        missing = [
            str(path.relative_to(REPO_ROOT))
            for path in REQUIRED_SECURITY_DOCS
            if not path.is_file()
        ]
        self.assertEqual(missing, [], f"Missing required security docs: {missing}")


class ThreatModelStructureTests(unittest.TestCase):
    text: ClassVar[str]
    threats: ClassVar[dict[str, dict[str, str]]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = _read(THREAT_MODEL)
        cls.threats = _parse_threats(cls.text)

    def test_method_is_stride_with_abuse_cases(self) -> None:
        self.assertRegex(self.text, r"(?i)STRIDE")
        self.assertRegex(self.text, r"(?i)abuse[- ]case")

    def test_assets_actors_boundaries_entry_points_present(self) -> None:
        for section in (
            r"(?im)^## .*\bAssets\b",
            r"(?im)^## .*\bActors\b",
            r"(?im)^## .*\bTrust boundaries\b",
            r"(?im)^## .*\bEntry points\b",
        ):
            with self.subTest(section=section):
                self.assertRegex(self.text, section)

    def test_all_required_threat_categories_covered(self) -> None:
        for category_name, id_prefixes in REQUIRED_THREAT_CATEGORIES:
            with self.subTest(category=category_name):
                self.assertRegex(
                    self.text,
                    re.compile(re.escape(category_name), re.IGNORECASE),
                    f"Threat model missing category section: {category_name}",
                )
                matching_ids = [
                    tid
                    for tid in self.threats
                    if any(tid.startswith(prefix) for prefix in id_prefixes)
                ]
                self.assertGreaterEqual(
                    len(matching_ids),
                    1,
                    f"Category {category_name} needs at least one threat ID "
                    f"with prefixes {id_prefixes}",
                )

    def test_threats_were_parsed(self) -> None:
        self.assertGreaterEqual(
            len(self.threats),
            20,
            f"Expected a substantial threat catalog; found {len(self.threats)}",
        )

    def test_every_threat_has_all_twelve_fields(self) -> None:
        self.assertEqual(
            len(REQUIRED_THREAT_FIELDS),
            12,
            "Test fixture must expect exactly twelve fields",
        )
        for threat_id, fields in sorted(self.threats.items()):
            with self.subTest(threat=threat_id):
                missing = [
                    name for name in REQUIRED_THREAT_FIELDS if name not in fields
                ]
                self.assertEqual(
                    missing,
                    [],
                    f"{threat_id} missing required fields: {missing}; "
                    f"found={sorted(fields)}",
                )
                for name, value in fields.items():
                    self.assertTrue(
                        value,
                        f"{threat_id} field '{name}' must be non-empty",
                    )
                self.assertEqual(
                    fields["Threat identifier"],
                    threat_id,
                    f"{threat_id} Threat identifier field must match heading id",
                )

    def test_every_critical_threat_has_planned_control_and_test(self) -> None:
        critical_ids: list[str] = []
        for threat_id, fields in self.threats.items():
            if re.search(r"(?i)\bcritical\b", fields["Risk rating"]):
                critical_ids.append(threat_id)
                with self.subTest(threat=threat_id, aspect="preventive"):
                    self.assertRegex(
                        fields["Preventive control"],
                        r"(?i)\bplanned\b",
                        f"{threat_id} preventive control must be marked Planned "
                        f"while runtime is absent (or explicitly describe "
                        f"implemented control once code exists)",
                    )
                    self.assertTrue(
                        len(fields["Preventive control"]) > len("Planned:"),
                        f"{threat_id} preventive control must describe a control",
                    )
                with self.subTest(threat=threat_id, aspect="verification"):
                    self.assertRegex(
                        fields["Verification method"],
                        r"(?i)(planned\s+test|test:)",
                        f"{threat_id} verification method must name a planned test",
                    )
        self.assertGreaterEqual(
            len(critical_ids),
            5,
            "Expected multiple Critical threats in the model",
        )
        # Matrix section must list critical threats with controls/tests
        self.assertRegex(self.text, r"(?i)Critical threat")
        self.assertIn("planned control", self.text.lower())

    def test_module_signing_and_isolation_escape_threats_present(self) -> None:
        self.assertTrue(
            any(tid.startswith("TM-MS-") for tid in self.threats),
            "Module-signing threat category IDs (TM-MS-*) required",
        )
        self.assertTrue(
            re.search(r"(?i)module[- ]signing", self.text),
            "Threat model must explicitly discuss module-signing threats",
        )
        self.assertTrue(
            re.search(r"(?i)isolation[- ]escape", self.text),
            "Threat model must explicitly include isolation-escape threats",
        )
        self.assertTrue(
            any(tid.startswith("TM-IB-") for tid in self.threats),
            "Isolation-boundary threat IDs (TM-IB-*) required",
        )

    def test_python_cannot_bypass_rust_stated_explicitly(self) -> None:
        self.assertRegex(
            self.text,
            PYTHON_CANNOT_BYPASS_RE,
            "Threat model must explicitly state that Python cannot bypass "
            "Rust enforcement",
        )

    def test_unverified_assumptions_marked(self) -> None:
        # Dedicated assumptions section plus inline Assumption markers
        self.assertRegex(self.text, r"(?im)^## .*\bAssumptions\b")
        assumption_markers = re.findall(
            r"(?i)\*\*Assumption:\*\*|\bAssumption:", self.text
        )
        self.assertGreaterEqual(
            len(assumption_markers),
            5,
            "Unverified assumptions must be explicitly marked as assumptions",
        )

    def test_major_components_covered(self) -> None:
        for component in (
            "Control plane",
            "Node agent",
            "PostgreSQL",
            "Module",
            "Policy",
            "Isolation",
            "Audit",
            "Recovery",
            "gRPC",
            "Unix-domain",
            "OCI",
            "Admin",
        ):
            with self.subTest(component=component):
                self.assertTrue(
                    re.search(re.escape(component), self.text, re.IGNORECASE),
                    f"Threat model must cover major component: {component}",
                )


class SecurityContractAssertionTests(unittest.TestCase):
    threat_model: ClassVar[str]
    requirements: ClassVar[str]
    boundaries: ClassVar[str]
    adr: ClassVar[str]
    all_text: ClassVar[str]
    runtime_present: ClassVar[bool]

    @classmethod
    def setUpClass(cls) -> None:
        cls.threat_model = _read(THREAT_MODEL)
        cls.requirements = _read(SECURITY_REQUIREMENTS)
        cls.boundaries = _read(TRUST_BOUNDARIES)
        cls.adr = _read(ADR_0002)
        cls.all_text = (
            f"{cls.threat_model}\n{cls.requirements}\n{cls.boundaries}\n{cls.adr}"
        )
        cls.runtime_present = _runtime_trees_present()

    def test_no_secrets_in_database_records_rule_exact(self) -> None:
        for doc_name, text in (
            ("THREAT_MODEL.md", self.threat_model),
            ("SECURITY_REQUIREMENTS.md", self.requirements),
            ("ADR-0002-security-boundaries.md", self.adr),
        ):
            with self.subTest(doc=doc_name):
                self.assertRegex(
                    text,
                    NO_SECRETS_IN_DB_RE,
                    f"{doc_name} must state the exact standing-contract rule: "
                    "never place secrets in source code, manifests, logs, "
                    "test fixtures, or database records",
                )

    def test_python_cannot_bypass_rust_across_security_set(self) -> None:
        for doc_name, text in (
            ("THREAT_MODEL.md", self.threat_model),
            ("SECURITY_REQUIREMENTS.md", self.requirements),
            ("TRUST_BOUNDARIES.md", self.boundaries),
            ("ADR-0002-security-boundaries.md", self.adr),
        ):
            with self.subTest(doc=doc_name):
                self.assertRegex(
                    text,
                    PYTHON_CANNOT_BYPASS_RE,
                    f"{doc_name} must restate Python cannot bypass Rust enforcement",
                )

    def test_uds_same_host_only_and_remote_mtls_grpc(self) -> None:
        self.assertRegex(
            self.all_text, r"(?i)mutually authenticated.*gRPC|gRPC.*mutual"
        )
        self.assertRegex(
            self.all_text,
            r"(?i)Unix-domain sockets?.*same-host|same-host.*Unix-domain",
        )

    def test_no_false_completion_or_unimplemented_shipped_claims(self) -> None:
        if self.runtime_present:
            self.skipTest("Runtime trees detected; completion-claim heuristics relaxed")
        for path in REQUIRED_SECURITY_DOCS:
            text = _read(path)
            for pattern in FALSE_COMPLETE_PATTERNS:
                with self.subTest(doc=path.name, pattern=pattern.pattern):
                    match = pattern.search(text)
                    self.assertIsNone(
                        match,
                        f"{path.name} contains disallowed completion claim: "
                        f"{match.group(0) if match else ''}",
                    )
            # Planned labeling should appear heavily while runtime is absent
            self.assertGreaterEqual(
                len(re.findall(r"(?i)\b[Pp]lanned\b", text)),
                3,
                f"{path.name} should mark controls/capabilities as Planned",
            )

    def test_attestation_and_tamper_proof_not_claimed_as_provided(self) -> None:
        for path in REQUIRED_SECURITY_DOCS:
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

    def test_cross_doc_tension_on_secrets_called_out(self) -> None:
        # Standing contract vs charter export wording must be acknowledged
        self.assertTrue(
            re.search(r"(?i)cross-doc tension", self.threat_model)
            or re.search(r"(?i)cross-doc tension", self.requirements)
            or re.search(r"(?i)cross-doc tension", self.adr),
            "Security docs must call out charter vs standing-contract tension "
            "on secrets in database records",
        )

    def test_adr_0002_status_accepted(self) -> None:
        self.assertRegex(self.adr, r"(?i)Status:\*?\*?\s*Accepted")

    def test_security_docs_cross_link(self) -> None:
        self.assertIn("SECURITY_REQUIREMENTS.md", self.threat_model)
        self.assertIn("TRUST_BOUNDARIES.md", self.threat_model)
        self.assertIn("ADR-0002", self.threat_model)
        self.assertIn("THREAT_MODEL.md", self.requirements)
        self.assertIn("THREAT_MODEL.md", self.boundaries)
        self.assertIn("THREAT_MODEL.md", self.adr)

    def test_deny_fail_closed_least_privilege_present(self) -> None:
        for phrase in ("Deny by default", "Fail closed", "Least privilege"):
            with self.subTest(phrase=phrase):
                self.assertRegex(
                    self.all_text,
                    re.compile(re.escape(phrase), re.IGNORECASE),
                )


class ThreatTraceabilityTests(unittest.TestCase):
    text: ClassVar[str]
    threats: ClassVar[dict[str, dict[str, str]]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = _read(THREAT_MODEL)
        cls.threats = _parse_threats(cls.text)

    def _section(self, start: str, end: str) -> str:
        self.assertEqual(self.text.count(start), 1, f"Expected one {start!r}")
        return self.text.split(start)[1].split(end)[0]

    def test_threat_ids_are_unique(self) -> None:
        ids = THREAT_HEADING_RE.findall(self.text)
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_threat_has_one_stride_classification(self) -> None:
        section = self._section("### 6.1 STRIDE", "## 7. Threat catalog")
        rows = re.findall(
            r"(?m)^\| (TM-[A-Z]+-\d+) \| [^|]+ \| ([STRIDE](?:, [STRIDE])*) \|$",
            section,
        )
        self.assertEqual(sorted(row[0] for row in rows), sorted(self.threats))
        used = {letter for row in rows for letter in row[1].split(", ")}
        self.assertEqual(used, set("STRIDE"))

    def test_critical_matrix_matches_critical_threats(self) -> None:
        section = self._section("## 8. Critical threat", "## 9. ")
        rows = re.findall(
            r"(?m)^\| (TM-[A-Z]+-\d+) \| [^|\s][^|]* \| [^|\s][^|]* \|$", section
        )
        critical = [
            tid
            for tid, fields in self.threats.items()
            if fields["Risk rating"] == "Critical"
        ]
        self.assertEqual(sorted(rows), sorted(critical))

    def test_all_threat_references_resolve(self) -> None:
        for path in REQUIRED_SECURITY_DOCS:
            with self.subTest(doc=path.name):
                references = set(re.findall(r"TM-[A-Z]+-\d+", _read(path)))
                self.assertEqual(references - set(self.threats), set())

    def test_every_threat_traces_to_a_requirement(self) -> None:
        rows = re.findall(r"(?m)^\| SR-[A-Z]+-\d+ \|.*$", _read(SECURITY_REQUIREMENTS))
        traced = set(re.findall(r"TM-[A-Z]+-\d+", "\n".join(rows)))
        self.assertEqual(set(self.threats) - traced, set())

    def test_trust_boundary_catalogs_match(self) -> None:
        summary = set(re.findall(r"(?m)^\| (TB-\d+) \|", self.text))
        catalog = set(re.findall(r"(?m)^### (TB-\d+) ", _read(TRUST_BOUNDARIES)))
        self.assertEqual(summary, catalog)

    def test_escape_and_recovery_abuse_cases_link_their_threats(self) -> None:
        for abuse_id, threat_ids in (
            ("AC-03", ("TM-IB-001",)),
            ("AC-09", ("TM-ID-004", "TM-NA-005")),
        ):
            with self.subTest(abuse_case=abuse_id):
                row = re.search(rf"(?m)^\| {abuse_id} \|.*$", self.text)
                assert row is not None
                for threat_id in threat_ids:
                    self.assertIn(threat_id, row.group(0))


class SecurityDocsInventoryHonestyTests(unittest.TestCase):
    def test_repository_status_acknowledges_unimplemented_runtime(self) -> None:
        if _runtime_trees_present():
            self.skipTest("Runtime present; inventory honesty heuristics differ")
        for path in REQUIRED_SECURITY_DOCS:
            text = _read(path)
            with self.subTest(doc=path.name):
                self.assertTrue(
                    re.search(r"(?i)not (yet )?implemented|not present|planned", text),
                    f"{path.name} must acknowledge unimplemented/planned status",
                )


if __name__ == "__main__":
    unittest.main()
