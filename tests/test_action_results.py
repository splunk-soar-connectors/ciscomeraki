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
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch
from urllib.parse import quote


ACTIONS = Path(__file__).resolve().parents[1] / "actions"
NETWORK = "L_fixture"
SERIAL = "AAAA-BBBB-CCCC"
MAC = "00:11:22:aa:bb:cc"


class ActionResultsTests(unittest.TestCase):
    def action(self, name, class_name, params, responses):
        phantom = SimpleNamespace(
            APP_SUCCESS=True, APP_ERROR=False, is_fail=lambda status: not status
        )
        modules = {
            "phantom": SimpleNamespace(app=phantom),
            "phantom.app": phantom,
            "actions": SimpleNamespace(BaseAction=object),
        }
        with patch.dict(sys.modules, modules):
            action = runpy.run_path(str(ACTIONS / f"ciscomeraki_{name}.py"))[class_name]()
        action._param = params
        action._action_result = Mock()
        action._action_result.set_status.side_effect = lambda status, *_: status
        action._connector = Mock()
        action._connector.get_action_identifier.return_value = name
        action._connector._utils._make_rest_call.side_effect = responses
        action._quote_path_segment = lambda value: quote(value, safe="")
        return action

    def test_update_verifies_network_and_sends_only_writable_fields(self):
        updated = {"networkId": NETWORK, "mac": MAC, "name": "renamed", "tags": ["a", "b"]}
        action = self.action(
            "update_device",
            "UpdateDevice",
            {
                "network_id": NETWORK,
                "serial": SERIAL,
                "name": "renamed",
                "tags": "a, b",
                "mac": MAC.upper(),
            },
            [(True, {"networkId": NETWORK, "mac": MAC}), (True, updated)],
        )

        self.assertTrue(action.execute())
        self.assertEqual(
            action._connector._utils._make_rest_call.call_args_list,
            [
                call(
                    endpoint=f"/devices/{SERIAL}", action_result=action._action_result, method="get"
                ),
                call(
                    endpoint=f"/devices/{SERIAL}",
                    action_result=action._action_result,
                    method="put",
                    json={"name": "renamed", "tags": ["a", "b"]},
                ),
            ],
        )
        action._action_result.add_data.assert_called_once_with(updated)
        action._action_result.update_summary.assert_called_once_with(
            {"device_updated": True, "serial": SERIAL}
        )

    def test_update_skips_write_when_network_or_mac_does_not_match(self):
        for device in (
            {"networkId": "L_other", "mac": MAC},
            {},
            {"networkId": NETWORK, "mac": "11:22:33:44:55:66"},
        ):
            with self.subTest(device=device):
                action = self.action(
                    "update_device",
                    "UpdateDevice",
                    {"network_id": NETWORK, "serial": SERIAL, "name": "renamed", "mac": MAC},
                    [(True, device)],
                )
                self.assertFalse(action.execute())
                action._connector._utils._make_rest_call.assert_called_once_with(
                    endpoint=f"/devices/{SERIAL}", action_result=action._action_result, method="get"
                )

    def test_remove_posts_serial_and_accepts_empty_response(self):
        action = self.action(
            "remove_device",
            "RemoveDevice",
            {"network_id": NETWORK, "serial": SERIAL},
            [(True, None)],
        )

        self.assertTrue(action.execute())
        action._connector._utils._make_rest_call.assert_called_once_with(
            endpoint=f"/networks/{NETWORK}/devices/remove",
            action_result=action._action_result,
            method="post",
            json={"serial": SERIAL},
        )
        action._action_result.add_data.assert_called_once_with(
            {"network_id": NETWORK, "serial": SERIAL, "removed": True}
        )

    def test_adaptive_settings_preserves_object_and_legacy_list(self):
        for response, rows in (
            ({"enabledNetworks": [NETWORK]}, [{"enabledNetworks": [NETWORK]}]),
            ([{"id": "1"}, {"id": "2"}], [{"id": "1"}, {"id": "2"}]),
        ):
            with self.subTest(response=response):
                action = self.action(
                    "list_adaptive_policy_settings",
                    "ListAdaptivePolicySettings",
                    {"organization_id": "1"},
                    [(True, response)],
                )

                self.assertTrue(action.execute())
                self.assertEqual(
                    action._action_result.add_data.call_args_list, [call(row) for row in rows]
                )
                action._action_result.update_summary.assert_called_once_with(
                    {"total_settings": len(rows)}
                )

    def test_firewall_lists_count_rules_instead_of_envelope_fields(self):
        for layer in (3, 7):
            for rules in ([], [{"comment": str(i)} for i in range(3)]):
                with self.subTest(layer=layer, rules=rules):
                    action = self.action(
                        f"list_l{layer}_firewall_rules",
                        f"ListL{layer}FirewallRules",
                        {"network_id": NETWORK},
                        [(True, {"rules": rules, "metadata": {}})],
                    )

                    self.assertTrue(action.execute())
                    self.assertEqual(
                        action._action_result.add_data.call_args_list,
                        [call(rule) for rule in rules],
                    )
                    action._action_result.update_summary.assert_called_once_with(
                        {"total_rules": len(rules)}
                    )
