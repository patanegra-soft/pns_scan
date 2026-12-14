# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Document kinds. A model that inherits the mixin is one; this module names none.

The kind says who manages its documents (``_scan_manager_group``): that group
sees every scan of the kind. Install the kind and it appears; uninstall it and
it goes.
"""

from odoo import api, models


def scan_kinds(env):
    """``{model name: model}`` of every document kind in this database."""
    mixin = env.registry.get('scan.kind.mixin')
    if mixin is None:
        return {}
    found = {}
    for name in mixin._inherit_children:
        cls = env.registry.get(name)
        if cls is not None and not cls._abstract and not cls._transient:
            found[name] = env[name]
    return found


class ScanKindMixin(models.AbstractModel):
    _name = 'scan.kind.mixin'
    _description = 'Scan document kind'

    # XML id of the group that manages this kind: it sees all its scans.
    _scan_manager_group = None

    @api.model
    def _scan_kind_label(self):
        """The kind as the user reads it. A kind gives its own translated label."""
        return self._description


class ResUsers(models.Model):
    _inherit = 'res.users'

    def scan_managed_kinds(self):
        """Model names of the kinds this user manages. Read by the record rule."""
        self.ensure_one()
        return [
            name for name, kind in scan_kinds(self.env).items()
            if kind._scan_manager_group and self.has_group(kind._scan_manager_group)
        ]
