"""Consistency checks for SOVEREIGN PRIME NEXUS™ product charter documents.

Uses the Python standard library only—no third-party dependencies.
These tests guard documentation accuracy during the charter phase when no
platform runtime yet exists in the repository.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_DOCS = (
    REPO_ROOT / "docs" / "product" / "PRODUCT_CHARTER.md",
    REPO_ROOT / "docs" / "product" / "MVP_SCOPE.md",
    REPO_ROOT / "docs" / "product" / "GLOSSARY.md",
    REPO_ROOT / "docs" / "decisions" / "ADR-0001-product-boundary.md",
)

FALSE_COMPLETE_PATTERNS = (
    re.compile(r"(?i)\b(is\s+fully\s+implemented|already\s+implemented|currently\s+ships|production[- ]ready\s+today)\b"),
    re.compile(r"(?i)\b(hardware[- ]backed\s+attestation\s+is\s+(available|implemented|supported))\b"),
    re.compile(r"(?i)\b(tamper[- ]proof\s+(audit\s+)?log(ging)?\s+is\s+(available|implemented|supported))\b"),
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


class ProductDocsExistenceTests(unittest.TestCase):
    def test_required_documents_exist(self) -> None:
        missing = [str(path.relative_to(REPO_ROOT)) for path in REQUIRED_DOCS if not path.is_file()]
        self.assertEqual(missing, [], f"Missing required product docs: {missing}")


class ProductDocsCrossReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.charter = _read(REQUIRED_DOCS[0])
        cls.mvp = _read(REQUIRED_DOCS[1])
        cls.glossary = _read(REQUIRED_DOCS[2])
        cls.adr = _read(REQUIRED_DOCS[3])
        cls.all_text = "\n".join([cls.charter, cls.mvp, cls.glossary, cls.adr])

    def test_charter_links_companions(self) -> None:
        self.assertIn("MVP_SCOPE.md", self.charter)
        self.assertIn("GLOSSARY.md", self.charter)
        self.assertIn("ADR-0001", self.charter)

    def test_mvp_links_companions(self) -> None:
        self.assertIn("PRODUCT_CHARTER.md", self.mvp)
        self.assertIn("GLOSSARY.md", self.mvp)
        self.assertIn("ADR-0001", self.mvp)

    def test_adr_links_companions(self) -> None:
        self.assertIn("PRODUCT_CHARTER.md", self.adr)
        self.assertIn("MVP_SCOPE.md", self.adr)
        self.assertIn("GLOSSARY.md", self.adr)

    def test_mvp_and_non_mvp_sections_explicit(self) -> None:
        self.assertRegex(self.mvp, r"(?im)^## .*\bIn-MVP\b")
        self.assertRegex(self.mvp, r"(?im)^## .*\bout of MVP\b|^## .*\bExplicitly out of MVP\b")
        self.assertIn("Out of MVP", self.mvp)

    def test_major_components_have_responsibilities(self) -> None:
        required_components = (
            "Control plane",
            "Node agent",
            "PostgreSQL",
            "Admin",
            "Audit",
            "Isolation",
            "Policy",
            "Module",
            "Recovery",
        )
        for name in required_components:
            with self.subTest(component=name):
                self.assertTrue(
                    re.search(re.escape(name), self.mvp, re.IGNORECASE),
                    f"MVP_SCOPE.md must define responsibility for {name}",
                )
                self.assertTrue(
                    re.search(re.escape(name), self.charter, re.IGNORECASE),
                    f"PRODUCT_CHARTER.md must mention {name}",
                )

    def test_unresolved_decisions_called_out(self) -> None:
        self.assertIn("Unresolved decisions", self.adr)
        self.assertIn("Unresolved decisions", self.mvp)
        # At least several deferred ADR topics must be listed
        for topic in (
            "Plane↔node",
            "signing",
            "Policy language",
            "Secret management",
            "Audit",
        ):
            with self.subTest(topic=topic):
                self.assertTrue(
                    re.search(re.escape(topic), self.adr, re.IGNORECASE)
                    or re.search(re.escape(topic.replace("↔", "<->")), self.adr, re.IGNORECASE),
                    f"ADR-0001 must list unresolved topic involving {topic}",
                )

    def test_linux_first_self_hosted_target(self) -> None:
        for doc_name, text in (
            ("charter", self.charter),
            ("mvp", self.mvp),
            ("adr", self.adr),
        ):
            with self.subTest(doc=doc_name):
                self.assertRegex(text, r"(?i)linux[- ]first")
                self.assertRegex(text, r"(?i)self[- ]hosted")

    def test_security_non_negotiables_present(self) -> None:
        for phrase in (
            "Deny by default",
            "Fail closed",
            "Least privilege",
            "verify-before-execute",
            "custom cryptography",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(
                    re.search(re.escape(phrase), self.all_text, re.IGNORECASE),
                    f"Product docs must include security phrase: {phrase}",
                )


class ProductDocsAccuracyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.docs = {path: _read(path) for path in REQUIRED_DOCS}
        cls.runtime_present = _runtime_trees_present()

    def test_repository_reality_acknowledged(self) -> None:
        mvp = self.docs[REQUIRED_DOCS[1]]
        self.assertRegex(mvp, r"(?i)not present")
        self.assertRegex(mvp, r"(?i)Current repository inventory")

    def test_no_false_completion_claims_while_runtime_absent(self) -> None:
        if self.runtime_present:
            self.skipTest("Runtime trees detected; completion-claim heuristics relaxed")
        for path, text in self.docs.items():
            for pattern in FALSE_COMPLETE_PATTERNS:
                with self.subTest(doc=path.name, pattern=pattern.pattern):
                    match = pattern.search(text)
                    self.assertIsNone(
                        match,
                        f"{path.name} contains disallowed completion claim: {match.group(0) if match else ''}",
                    )

    def test_attestation_and_tamper_proof_not_claimed_as_features(self) -> None:
        for path, text in self.docs.items():
            with self.subTest(doc=path.name):
                # Allowed to discuss as out-of-scope / not claimed; forbidden to assert as available.
                self.assertFalse(
                    re.search(
                        r"(?i)provides\s+hardware[- ]backed\s+attestation|includes\s+tamper[- ]proof\s+logging",
                        text,
                    ),
                    f"{path.name} must not claim attestation/tamper-proof logging as provided",
                )

    def test_glossary_defines_core_terms(self) -> None:
        glossary = self.docs[REQUIRED_DOCS[2]]
        for term in (
            "Control plane",
            "Node agent",
            "Module",
            "Verify-before-execute",
            "Policy-governed execution",
            "Audit logging",
            "Recovery workflow",
            "OCI isolation",
            "MVP",
        ):
            with self.subTest(term=term):
                self.assertTrue(
                    re.search(re.escape(term), glossary, re.IGNORECASE),
                    f"GLOSSARY.md must define {term}",
                )

    def test_planned_vs_present_language_in_mvp_inventory(self) -> None:
        mvp = self.docs[REQUIRED_DOCS[1]]
        # Inventory table should mark runtime rows as not present while docs may be present.
        self.assertGreaterEqual(
            len(re.findall(r"(?i)\*\*Not present\*\*", mvp)),
            5,
            "MVP inventory should mark multiple runtime components as Not present during charter phase",
        )


class ProductDocsInternalConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.charter = _read(REQUIRED_DOCS[0])
        cls.mvp = _read(REQUIRED_DOCS[1])
        cls.adr = _read(REQUIRED_DOCS[3])

    def test_shared_mvp_capability_phrases(self) -> None:
        shared = (
            "Python",
            "Rust",
            "PostgreSQL",
            "signed",
            "policy",
            "audit",
            "recovery",
            "Podman",
        )
        for phrase in shared:
            with self.subTest(phrase=phrase):
                pattern = re.compile(re.escape(phrase), re.IGNORECASE)
                self.assertIsNotNone(pattern.search(self.charter), f"charter missing {phrase}")
                self.assertIsNotNone(pattern.search(self.mvp), f"mvp missing {phrase}")
                self.assertIsNotNone(pattern.search(self.adr), f"adr missing {phrase}")

    def test_adr_status_accepted_charter_phase(self) -> None:
        self.assertRegex(self.adr, r"(?i)Status:\*?\*?\s*Accepted")
        self.assertRegex(self.adr, r"(?i)charter phase")


if __name__ == "__main__":
    unittest.main()
