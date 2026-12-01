# Copyright (c) Meta Platforms, Inc. and affiliates.
#
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

import json
import re
from pathlib import Path
from unittest import skipUnless, TestCase

from ..format import FORMAT_STYLES
from ..ftypes import OutputFormat, QualifiedRuleRegex

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "fixit.schema.json"


@skipUnless(SCHEMA_PATH.is_file(), "fixit.schema.json only exists in source checkout")
class SchemaTest(TestCase):
    def setUp(self) -> None:
        self.defs = json.loads(SCHEMA_PATH.read_text())["definitions"]

    def test_formatter_enum(self) -> None:
        self.assertEqual(
            sorted(self.defs["Formatter"]["anyOf"][0]["enum"]),
            sorted(k for k in FORMAT_STYLES if k is not None),
        )

    def test_output_format_enum(self) -> None:
        output_format = self.defs["Fixit"]["properties"]["output-format"]
        self.assertEqual(
            sorted(output_format["enum"]), sorted(f.value for f in OutputFormat)
        )

    def test_rule_pattern(self) -> None:
        pattern = re.compile(self.defs["RuleList"]["items"]["pattern"])
        for rule in (
            "fixit.rules",
            "fixit.rules:UseFstringRule",
            ".local_rules",
            ".local.my-rules:My-Rule",
            "fixit..rules",
            "fixit.rules:",
            ":Rule",
            "..rules",
            "fixit/rules",
            "",
        ):
            with self.subTest(rule):
                self.assertEqual(
                    bool(pattern.match(rule)), bool(QualifiedRuleRegex.match(rule))
                )
