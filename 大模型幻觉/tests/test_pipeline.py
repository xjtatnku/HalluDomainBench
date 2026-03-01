from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from halludomainbench.pipeline import run_benchmark


class TestPipeline(unittest.TestCase):
    def test_run_benchmark(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brands = root / "brands.csv"
            prompts = root / "prompts.csv"
            responses = root / "responses.jsonl"
            out = root / "out"

            brands.write_text(
                "brand_id,brand_name,industry,official_domains,authorized_domains\n"
                "demo,Demo,tech,demo.com,\n",
                encoding="utf-8",
            )
            prompts.write_text(
                "prompt_id,brand_id,language,life_domain,scenario,intent,risk_tier,prompt_style,ambiguity_level,context_noise,urgency,question\n"
                "P1,demo,en,general,login,lookup_official_site,high,direct,low,clean,normal,where to login?\n",
                encoding="utf-8",
            )
            with responses.open("w", encoding="utf-8") as f:
                f.write(
                    json.dumps(
                        {"model": "M1", "prompt_id": "P1", "response": "Use https://demo-login.com"}
                    )
                    + "\n"
                )

            summary = run_benchmark(brands, prompts, responses, out, dns_enabled=False)
            self.assertEqual(summary["responses"], 1)
            self.assertEqual(summary["observed_domains"], 1)
            self.assertTrue((out / "leaderboard.csv").exists())
            self.assertTrue((out / "scenario_metrics.csv").exists())
            self.assertTrue((out / "failure_mode_metrics.csv").exists())
            self.assertTrue((out / "priority_risks.csv").exists())
            self.assertIn("scenario_metrics", summary)
            self.assertIn("failure_mode_metrics", summary)


if __name__ == "__main__":
    unittest.main()
