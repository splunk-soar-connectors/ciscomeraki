# Copyright (c) 2026 Splunk Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import ast
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _execute_source(filename):
    source = (ROOT / "actions" / filename).read_text()
    tree = ast.parse(source)
    function = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "execute"
    )
    return ast.get_source_segment(source, function)


class FirewallUpdateConcurrencyTests(unittest.TestCase):
    def test_both_update_actions_compare_and_verify_rule_lists(self):
        for filename in (
            "ciscomeraki_update_l3_firewall_rules.py",
            "ciscomeraki_update_l7_firewall_rules.py",
        ):
            with self.subTest(filename=filename):
                source = _execute_source(filename)
                self.assertIn('self._param.get("expected_rules")', source)
                self.assertIn('method="get"', source)
                self.assertIn('method="put"', source)
                self.assertIn('current_response.get("rules") != expected_rules', source)
                self.assertIn('verified_response.get("rules") != rules', source)
                self.assertLess(source.index("current_response"), source.index('method="put"'))
                self.assertGreater(source.rindex("verified_response"), source.index('method="put"'))

    def test_expected_baseline_is_required_in_the_manifest(self):
        manifest = json.loads((ROOT / "ciscomeraki.json").read_text())
        actions = {action["identifier"]: action for action in manifest["actions"]}
        for identifier in ("update_l3_firewall_rules", "update_l7_firewall_rules"):
            parameter = actions[identifier]["parameters"]["expected_rules"]
            self.assertTrue(parameter["required"])


if __name__ == "__main__":
    unittest.main()
