# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Odoo 15 runs the owl1 module with ``__manifest_o15__.py``.

This module loads no web assets, so the two manifests are the same.
"""
import ast
from pathlib import Path

OWL1 = Path(__file__).resolve().parents[1] / 'stacks' / 'owl1' / 'pns_scan'


def _manifest(name):
    return ast.literal_eval((OWL1 / name).read_text(encoding='utf-8'))


def test_o15_manifest_matches_14():
    assert _manifest('__manifest_o15__.py') == _manifest('__manifest__.py')
