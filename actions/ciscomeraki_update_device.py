# This source file is ciscomeraki_update_device.py.
#
# Copyright (c) 2025-2026 Splunk Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software distributed under
# the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the License for the specific language governing permissions
# and limitations under the License.

import phantom.app as phantom

import ciscomeraki_consts as consts
from actions import BaseAction


class UpdateDevice(BaseAction):
    """Class to handle the update device action."""

    def execute(self):
        """Execute the update device action.

        Returns:
            bool: Success/failure
        """
        self._connector.save_progress(consts.EXECUTION_START_MSG.format("update_device"))

        # Validate required parameters
        network_id = self._param.get("network_id")
        serial = self._param.get("serial")

        if not network_id:
            return self._action_result.set_status(
                phantom.APP_ERROR, consts.ERROR_REQUIRED_PARAM.format(key="network_id")
            )

        if not serial:
            return self._action_result.set_status(
                phantom.APP_ERROR, consts.ERROR_REQUIRED_PARAM.format(key="serial")
            )

        # Prepare update data
        update_data = {}
        if self._param.get("name"):
            update_data["name"] = self._param["name"]
        if self._param.get("tags"):
            update_data["tags"] = [
                value.strip() for value in self._param["tags"].split(",") if value.strip()
            ]
        if not update_data:
            return self._action_result.set_status(
                phantom.APP_ERROR, "Specify a device name or tags to update"
            )

        # The Dashboard update endpoint is global to the serial, so verify the requested network first.
        endpoint = consts.UPDATE_DEVICE.format(serial=self._quote_path_segment(serial))
        ret_val, device = self._connector._utils._make_rest_call(
            endpoint=endpoint,
            action_result=self._action_result,
            method="get",
        )
        if phantom.is_fail(ret_val):
            return self._action_result.get_status()

        if not isinstance(device, dict) or device.get("networkId") != network_id:
            return self._action_result.set_status(
                phantom.APP_ERROR, "Device does not belong to the specified network"
            )

        mac = self._param.get("mac")
        if mac and mac.casefold() != str(device.get("mac", "")).casefold():
            return self._action_result.set_status(
                phantom.APP_ERROR,
                "The Dashboard API does not support changing a device MAC address",
            )

        ret_val, response = self._connector._utils._make_rest_call(
            endpoint=endpoint,
            action_result=self._action_result,
            method="put",
            json=update_data,
        )

        if phantom.is_fail(ret_val):
            return self._action_result.get_status()

        # Process response
        self._action_result.add_data(response)

        summary = {"device_updated": True, "serial": serial}
        self._action_result.update_summary(summary)

        return self._action_result.set_status(
            phantom.APP_SUCCESS,
            consts.ACTION_SUCCESS_RESPONSE.format(
                action=" ".join(
                    [
                        i.capitalize() if idx > 0 else i
                        for idx, i in enumerate(self._connector.get_action_identifier().split("_"))
                    ]
                )
            ),
        )
