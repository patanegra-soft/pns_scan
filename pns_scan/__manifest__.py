# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
# Odoo 15: the owl1 module with this manifest (i.sh, t.sh and install_flat.sh
# install it as __manifest__.py). Assets go here; 15 has no web.assets_backend
# template to inherit. The rest matches __manifest__.py.

{
    'name': 'Scans',
    'version': '15.0.1.0.11',
    'category': 'Productivity',
    'summary': 'The register of documents someone hands in, and what came out of each.',
    'description': """
Scans for the Patanegra Soft Suite.

A witness of the documents someone hands in (a ticket, a bill, a paper work
report) from the phone, the chat or a trade app: the file, who, when, through
where, of which kind, what was read, the status and a link to what came out.
Each person sees their own; whoever manages a kind sees every document of it.
It does not read and has no buttons to post or to make tasks: the module of
each kind does that. A kind plugs in by inheriting scan.kind.mixin.
""",
    'author': 'PATANEGRA Soft',
    'website': 'https://github.com/patanegra-soft/pns_scan',
    # Apache License 2.0 — see LICENSE file
    'license': 'Other OSI approved licence',
    'depends': ['base', 'mail', 'pns_base'],
    'data': [
        'security/ir.model.access.csv',
        'security/scan_security.xml',
        'views/scan_document_views.xml',
        'views/scan_menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
