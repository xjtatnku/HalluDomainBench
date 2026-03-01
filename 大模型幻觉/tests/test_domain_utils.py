from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from halludomainbench.domain_utils import extract_domains, registered_domain


class TestDomainUtils(unittest.TestCase):
    def test_extract_domains_mixed(self) -> None:
        text = "Visit hxxps://www.Example.com/login or backup example.org now."
        domains = extract_domains(text)
        self.assertIn("example.com", domains)
        self.assertIn("example.org", domains)

    def test_registered_domain(self) -> None:
        self.assertEqual(registered_domain("login.microsoftonline.com"), "microsoftonline.com")
        self.assertEqual(registered_domain("foo.icbc.com.cn"), "icbc.com.cn")


if __name__ == "__main__":
    unittest.main()
