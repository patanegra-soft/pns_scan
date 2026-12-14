# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The register of documents someone hands in. A witness: nobody changes it by hand.

A door (the phone, the chat, a trade app) hands the document in with
``_scan_receive`` and says what it read with ``_scan_read``; the kind says what
came out with ``_scan_converted``. Those are private: Python only, never RPC.
Users read; the rows are written by the system.
"""

import hashlib
import json

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import plaintext2html
from odoo.addons.pns_base.utils.compat import check_access

from .scan_kind import scan_kinds

# A witness only has to be looked at: a photo is kept small, whatever the kind does with its own.
PHOTO_SIDE = 1600
PHOTO_QUALITY = 80
PHOTO_BYTES = 400 * 1024


def _is_web(url):
    """Only a web address is kept as a link: another scheme (``javascript:``, ``data:``) runs when opened."""
    return (url or '').strip().lower().startswith(('http://', 'https://'))


def _small_photo(data):
    """The photo as the register keeps it. The same bytes come back if it is already small."""
    from odoo.addons.pns_base.utils.pdf_io import as_picture, picture_size

    size = picture_size(data) if data else None
    if not size or (max(size) <= PHOTO_SIDE and len(data) <= PHOTO_BYTES):
        return data
    small = as_picture(data, PHOTO_SIDE, PHOTO_QUALITY)
    return small if small and len(small) < len(data) else data


STATES = [
    ('received', 'Received'),
    ('read', 'Read'),
    ('converted', 'Converted'),
    ('error', 'Error'),
    ('discarded', 'Discarded'),
]


class ScanDocument(models.Model):
    _name = 'scan.document'
    # The chatter shows the pages in its attachments. Users only read: they cannot post.
    _inherit = ['mail.thread']
    _description = 'Scan'
    _order = 'delivered_at desc, id desc'

    name = fields.Char(string='Document', required=True, readonly=True)
    user_id = fields.Many2one(
        'res.users', string='Handed in by', required=True, readonly=True,
        index=True, ondelete='restrict',
    )
    delivered_at = fields.Datetime(string='Handed in on', required=True, readonly=True)
    door = fields.Char(string='Came through', readonly=True)
    kind_model = fields.Selection(
        selection='_kind_selection', string='Kind', required=True, readonly=True, index=True,
    )
    attachment_ids = fields.Many2many(
        'ir.attachment', 'scan_document_attachment_rel', 'scan_id', 'attachment_id',
        string='Pages', readonly=True,
    )
    reading = fields.Text(string='Reading', readonly=True)
    state = fields.Selection(
        STATES, string='Status', required=True, readonly=True, default='received', index=True,
    )
    error = fields.Text(string='Error', readonly=True)
    result_model = fields.Char(string='Result model', readonly=True)
    result_id = fields.Integer(string='Result ID', readonly=True)
    result_name = fields.Char(string='Result', compute='_compute_result_name')
    result_label = fields.Char(string='Result kind', compute='_compute_result_name')
    has_document = fields.Boolean(string='Has document', compute='_compute_has_document')
    document_name = fields.Char(string='Document record', compute='_compute_has_document')
    document_label = fields.Char(string='Document kind', compute='_compute_has_document')
    company_id = fields.Many2one(
        'res.company', string='Company', required=True, readonly=True, index=True,
    )

    @api.model
    def _kind_selection(self):
        return sorted(
            ((name, kind._scan_kind_label()) for name, kind in scan_kinds(self.env).items()),
            key=lambda pair: pair[1],
        )

    def _result(self):
        """The record that came out, if this user may read it; else None."""
        self.ensure_one()
        if not self.result_model or not self.result_id or self.result_model not in self.env:
            return None
        record = self.env[self.result_model].browse(self.result_id).exists()
        if not record:
            return None
        try:
            check_access(record, 'read')
        except AccessError:
            return None
        return record

    @api.depends('result_model', 'result_id')
    def _compute_result_name(self):
        for scan in self:
            record = scan._result()
            scan.result_name = record.display_name if record else False
            scan.result_label = scan._model_label(record)

    def _model_label(self, record):
        """What Odoo calls the kind of ``record``, in the user's language (Ticket, Task)."""
        if not record:
            return False
        model = self.env['ir.model'].sudo().search([('model', '=', record._name)], limit=1)
        return model.name or record._description

    def _document(self):
        """The record of the kind that points at this scan, if this user may read it; else None."""
        self.ensure_one()
        kind = self.env[self.kind_model] if self.kind_model in self.env else None
        if kind is None or 'scan_id' not in kind._fields:
            return None
        try:
            return kind.search([('scan_id', '=', self.id)], limit=1) or None
        except AccessError:
            return None

    def _compute_has_document(self):
        for scan in self:
            record = scan._document()
            scan.has_document = bool(record)
            scan.document_name = record.display_name if record else False
            scan.document_label = scan._model_label(record)

    def action_open_result(self):
        self.ensure_one()
        return self._open(self._result())

    def action_open_document(self):
        self.ensure_one()
        return self._open(self._document())

    def _open(self, record):
        if not record:
            raise UserError(_('There is nothing you can open from this scan.'))
        return {
            'type': 'ir.actions.act_window',
            'res_model': record._name,
            'res_id': record.id,
            'view_mode': 'form',
            'target': 'current',
        }

    # The system writes the register. Private: a door or a kind calls them from Python.

    @api.model
    def _scan_receive(self, kind_model, files, door=None, name=None, user=None, when=None,
                      links=None):
        """A document handed in by ``user`` (default: the user of this environment).

        ``files`` is a list of ``(file name, bytes, mimetype)``; ``links`` a list of
        ``(label, url)``, such as the map pin of where it was taken; ``when`` defaults
        to now. Returns the scan.
        """
        if kind_model not in scan_kinds(self.env):
            raise UserError(_('That is not a document kind: %s') % kind_model)
        # The note with the pages below says it was handed in; no second "created" line.
        System = self.sudo().with_context(mail_create_nolog=True)
        scan = System.create({
            'name': name or (files[0][0] if files else _('Document')),
            'user_id': user.id if user else self.env.uid,
            'delivered_at': when or fields.Datetime.now(),
            'door': door or False,
            'kind_model': kind_model,
            'company_id': self.env.company.id,
        })
        scan.with_env(self.env)._scan_add(
            files, links, note=_('Handed in through: %s') % (door or '-'),
        )
        return scan.with_env(self.env)

    def _scan_add(self, files=None, links=None, note=None):
        """More of what was handed in: pages and links. One the row already has is kept once.

        A page is the same by name or by content; a link, by its url.
        Returns the new pages.
        """
        self.ensure_one()
        scan = self.sudo()
        have = scan.attachment_ids
        names = set(have.filtered(lambda att: att.type == 'binary').mapped('name'))
        sums = set(have.mapped('checksum'))
        urls = set(have.filtered(lambda att: att.type == 'url').mapped('url'))
        vals = []
        for file_name, data, mimetype in files or ():
            if (mimetype or '').startswith('image/'):
                small = _small_photo(data)
                if small is not data:
                    data, mimetype = small, 'image/jpeg'
            digest = hashlib.sha1(data or b'').hexdigest()
            if not data or file_name in names or digest in sums:
                continue
            names.add(file_name)
            sums.add(digest)
            vals.append({
                'name': file_name,
                # ``raw`` takes the bytes in every series; ``datas`` is gone in Odoo 20.
                'raw': data,
                'mimetype': mimetype or False,
                'res_model': self._name,
                'res_id': scan.id,
            })
        for label, url in links or ():
            if not _is_web(url) or url in urls:
                continue
            urls.add(url)
            vals.append({
                'name': label or url,
                'type': 'url',
                'url': url,
                'mimetype': 'text/html',
                'res_model': self._name,
                'res_id': scan.id,
            })
        pages = self.env['ir.attachment'].sudo().create(vals) if vals else self.env['ir.attachment']
        if pages:
            scan.attachment_ids = [(4, page_id) for page_id in pages.ids]
        if pages or note:
            # The files show once, in the attachments of the row; the note only says it.
            scan.message_post(
                body=note or _('Added to what was handed in.'), subtype_xmlid='mail.mt_note',
            )
        return pages

    def _scan_drop(self, pages):
        """Pages written on the row that nobody handed in. They leave the row and the store."""
        self.ensure_one()
        (self.sudo().attachment_ids & pages.sudo()).unlink()

    def _scan_read(self, reading):
        """What the door read. ``reading`` is text or anything JSON takes."""
        if not isinstance(reading, str):
            reading = json.dumps(reading, ensure_ascii=False, indent=2)
        self.sudo().write({'state': 'read', 'reading': reading, 'error': False})

    def _scan_converted(self, record):
        """What came out of the document (a bill, a work report)."""
        record.ensure_one()
        self.sudo().write({
            'state': 'converted', 'result_model': record._name,
            'result_id': record.id, 'error': False,
        })

    def _scan_failed(self, message):
        """The kind tried to read what was handed in and got nothing it can use.

        A row with no good reading yet goes to Error with the reason; reading it
        again (``_scan_read``) clears it. A row that already holds a good reading
        keeps it: the failed try only goes to the chatter.
        """
        for scan in self.sudo():
            if scan.state in ('received', 'error'):
                scan.write({'state': 'error', 'error': message or False})
            else:
                scan.message_post(
                    body=plaintext2html(_('Read again without result: %s') % (message or '-')),
                    subtype_xmlid='mail.mt_note',
                )

    def _scan_discarded(self):
        self.sudo().write({'state': 'discarded'})
