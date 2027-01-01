# This source file is __init__.py.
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

import re
from urllib.parse import quote

import phantom.app as phantom
from phantom.action_result import ActionResult

MERAKI_PATH_IDENTIFIER = re.compile(r"[A-Za-z0-9_-]+")


class InvalidMerakiPathIdentifier(ValueError):
    """Raised when an action parameter cannot be an opaque Meraki path identifier."""


class BaseAction:
    """Base Action class to generate the action objects."""

    def __init__(self, connector, param):
        """Prepare constructor for actions.

        :param connector: Vision connector object
        :param param: Parameter dictionary
        """
        self._connector = connector
        self._action_result = connector.add_action_result(ActionResult(dict(param)))
        self._param = param

    @staticmethod
    def _quote_path_segment(value):
        """Validate and encode an opaque Meraki identifier as one path segment."""
        if not isinstance(value, str) or not MERAKI_PATH_IDENTIFIER.fullmatch(value):
            raise InvalidMerakiPathIdentifier(
                "Meraki path identifiers may contain only letters, numbers, underscores, and hyphens"
            )
        return quote(value, safe="")

    def set_invalid_identifier_status(self, exc):
        """Return a parameter-validation failure for a rejected path identifier."""
        return self._action_result.set_status(phantom.APP_ERROR, str(exc))
