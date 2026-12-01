# Copyright (c) Meta Platforms, Inc. and affiliates.
#
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

import libcst as cst
import libcst.matchers as m

from fixit import CodePosition, CodeRange, Invalid, LintRule, Valid


class NoRedundantImportAlias(LintRule):
    """
    Remove import aliases that rebind a name to itself, like ``import os as os``
    or ``from foo import bar as bar``. The alias has no effect at runtime, so
    dropping it leaves an import that binds exactly the same name.

    Dotted module imports like ``import os.path as path`` are left alone,
    because the alias does change which name gets bound.

    Type checkers treat ``import X as X`` and ``from Y import X as X`` as an
    explicit re-export: in stub files (PEP 484), in mypy with
    ``--no-implicit-reexport``, and in pyright's strict mode. Don't enable this
    rule in code that uses this idiom to re-export names; use ``__all__``
    there instead.
    """

    MESSAGE: str = (
        "Redundant import alias: the name is bound to itself. Remove the `as` clause."
    )

    VALID = [
        Valid("import os"),
        Valid("import os as operating_system"),
        Valid("import os.path as path"),
        Valid("import os.path as os"),
        Valid("from foo import bar"),
        Valid("from foo import bar as baz"),
        Valid("from . import bar as baz"),
        Valid("from foo import (bar, baz as qux)"),
    ]

    INVALID = [
        Invalid(
            "import os as os",
            expected_replacement="import os",
            range=CodeRange(start=CodePosition(1, 7), end=CodePosition(1, 15)),
        ),
        Invalid(
            "from foo import bar as bar",
            expected_replacement="from foo import bar",
            range=CodeRange(start=CodePosition(1, 16), end=CodePosition(1, 26)),
        ),
        Invalid(
            "from . import bar as bar",
            expected_replacement="from . import bar",
        ),
        Invalid(
            "import os as os, sys",
            expected_replacement="import os, sys",
        ),
        Invalid(
            "from foo import bar as bar, baz as qux, quux as quux",
            expected_replacement="from foo import bar, baz as qux, quux",
        ),
        Invalid(
            """
            from foo import (
                bar as bar,
                baz,
            )
            """,
            expected_replacement="""
            from foo import (
                bar,
                baz,
            )
            """,
        ),
        Invalid(
            """
            from foo import (
                bar as  # keep this comment
                bar,
            )
            """,
            # Removing the alias would drop the comment, so don't autofix.
            expected_replacement=None,
        ),
    ]

    def visit_ImportAlias(self, node: cst.ImportAlias) -> None:
        asname = node.asname
        if asname is None:
            return
        # `import a.b as b` binds a different name than `import a.b`, so only
        # plain names can have a redundant alias.
        if not isinstance(node.name, cst.Name) or not isinstance(asname.name, cst.Name):
            return
        if node.name.value != asname.name.value:
            return

        if m.findall(asname, m.Comment()):
            self.report(node)
        else:
            self.report(node, replacement=node.with_changes(asname=None))
