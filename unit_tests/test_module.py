# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Module shape: manifests, rights, the witness written by the system, and the Spanish catalog."""
import ast
import filecmp
import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_COMMON = _ROOT / 'common'
_STACKS = ('owl1', 'owl2', 'owl3')


def _manifest(stack):
    path = _ROOT / 'stacks' / stack / 'pns_scan' / '__manifest__.py'
    return ast.literal_eval(path.read_text(encoding='utf-8'))


def _read(*parts):
    return _COMMON.joinpath(*parts).read_text(encoding='utf-8')


def _body(source, name):
    return source.split('    def %s(' % name, 1)[1].split('\n    def ', 1)[0]


def test_the_stacks_are_the_same_addon_and_its_data_exists():
    assert _manifest('owl1') == _manifest('owl2') == _manifest('owl3')
    # Outside static/src owl3 is byte-identical to owl2.
    same = filecmp.dircmp(_ROOT / 'stacks' / 'owl2' / 'pns_scan', _ROOT / 'stacks' / 'owl3' / 'pns_scan')
    assert not same.diff_files and not same.left_only and not same.right_only
    for stack in _STACKS:
        info = _manifest(stack)
        assert info['depends'] == ['base', 'mail', 'pns_base']
        for rel in info['data']:
            own = _ROOT / 'stacks' / stack / 'pns_scan' / rel
            assert own.exists() or (_COMMON / rel).exists(), (stack, rel)
    for name in ('icon.png', 'index.html', 'LICENSE', 'NOTICE'):
        assert (_COMMON / 'static' / 'description' / name).exists(), name
    assert not list(_ROOT.rglob('migrations'))


def test_the_module_names_no_kind_door_or_group_of_another_module():
    for path in _COMMON.rglob('*'):
        if path.suffix in ('.py', '.xml', '.csv'):
            text = path.read_text(encoding='utf-8')
            for word in ('account.', 'pns_bills', 'cmms.', 'pns_cmms', 'secretary', 'chatboo'):
                assert word not in text, (path.name, word)


def test_users_only_read_and_the_system_writes():
    acl = [row for row in _read('security', 'ir.model.access.csv').splitlines()[1:] if row.strip()]
    assert 'model_scan_document,base.group_user,1,0,0,0' in acl[0]
    assert all(',base.group_user,1,0,0,0' in row or ',base.group_system,' in row for row in acl)
    source = _read('models', 'scan_document.py')
    # Every writer is private (no RPC), and they are the only ones that go as the system.
    writers = ('_scan_receive', '_scan_add', '_scan_drop',
               '_scan_read', '_scan_converted', '_scan_failed', '_scan_discarded')
    for name in writers:
        assert '.sudo()' in _body(source, name), name
    assert source.count('.sudo()') == 10
    # The name of a kind is the only other thing read as the system: Odoo's own word for it.
    assert "self.env['ir.model'].sudo().search(" in _body(source, '_model_label')
    receive = _body(source, '_scan_receive')
    assert receive.index('not in scan_kinds(self.env)') < receive.index('self.sudo()')
    assert "'user_id': user.id if user else self.env.uid," in receive
    add = _body(source, '_scan_add')
    assert "'raw': data," in add and "'datas'" not in source
    # Where it was taken is part of what was handed in: a link, kept once per url.
    assert "'type': 'url'," in add and 'url in urls' in add
    # A witness keeps photos small on arrival; the kind is not asked.
    assert '_small_photo(data)' in add
    # Nothing runs on each update.
    assert not (_COMMON / 'data').exists()
    # Only pages of this row can be dropped.
    assert '(self.sudo().attachment_ids & pages.sudo()).unlink()' in _body(source, '_scan_drop')
    # What the user may open is asked as the user, with the helper of pns_base.
    assert "check_access(record, 'read')" in _body(source, '_result')
    assert 'from odoo.addons.pns_base.utils.compat import check_access' in source
    assert '.sudo()' not in _body(source, '_result') and '.sudo()' not in _body(source, 'action_open_result')
    # No key of the context opens anything; the one used only keeps the chatter to one note.
    assert 'env.context' not in source
    assert source.count('with_context') == source.count('with_context(mail_create_nolog=True)') == 1


def test_only_a_web_address_is_kept_as_a_link():
    source = _read('models', 'scan_document.py')
    assert 'if not _is_web(url) or url in urls:' in _body(source, '_scan_add')
    tree = ast.parse(source)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_is_web')
    space = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), 'scan_document.py', 'exec'), space)
    is_web = space['_is_web']
    assert is_web('https://maps.example.com/?q=0,0') and is_web(' HTTP://example.com')
    for url in ('javascript:alert(1)', ' JavaScript:alert(1)', 'data:text/html,<b>x</b>',
                'vbscript:x', '//example.com', '', None):
        assert not is_web(url), url


def test_error_is_only_for_a_row_with_nothing_read_yet():
    failed = _body(_read('models', 'scan_document.py'), '_scan_failed')
    assert "if scan.state in ('received', 'error'):" in failed
    assert "scan.write({'state': 'error', 'error': message or False})" in failed
    # A good reading stays; the failed try is a note, its text escaped.
    assert 'body=plaintext2html(' in failed and "subtype_xmlid='mail.mt_note'" in failed
    # Reading it again clears the reason.
    assert "'error': False" in _body(_read('models', 'scan_document.py'), '_scan_read')


def test_each_sees_their_own_and_whoever_manages_a_kind_sees_all_of_it():
    rules = _read('security', 'scan_security.xml')
    assert "[('user_id', '=', user.id)]" in rules
    assert "[('kind_model', 'in', user.scan_managed_kinds())]" in rules
    assert "[('company_id', 'in', company_ids)]" in rules
    kinds = _read('models', 'scan_kind.py')
    assert "mixin._inherit_children" in kinds
    managed = _body(kinds, 'scan_managed_kinds')
    assert 'kind._scan_manager_group and self.has_group(kind._scan_manager_group)' in managed
    assert '.sudo()' not in kinds


def test_menus_and_lists():
    menus = _read('views', 'scan_menus.xml')
    assert 'web_icon="pns_scan,static/description/icon.png"' in menus
    views = _read('views', 'scan_document_views.xml')
    for search in views.split('<search')[1:]:
        assert '<group' not in search.split('</search>', 1)[0]
    body = views.split('id="scan_document_tree"', 1)[1].split('</tree>', 1)[0]
    fields = re.findall(r'<field name="\w+"[^>]*/>', body.split('<tree', 1)[1])
    assert fields and all('optional=' in field for field in fields)
    form = views.split('id="scan_document_form"', 1)[1].split('</form>', 1)[0]
    assert 'create="false" edit="false" delete="false"' in form
    # Each button says what it opens: the kind as Odoo names it and the record's name.
    assert 'Open the' not in form
    assert '<field name="document_label" class="o_stat_value"/>' in form
    assert '<field name="result_label" class="o_stat_value"/>' in form
    # The pages show once, in the attachments of the chatter; the notes carry no files.
    assert '<field name="message_ids" widget="mail_thread"/>' in form
    assert 'many2many_binary' not in form
    source = _read('models', 'scan_document.py')
    assert 'attachment_ids=' not in _body(source, '_scan_add')
    assert 'scan.with_env(self.env)._scan_add(' in _body(source, '_scan_receive')
    # The document of the kind is found as the user, through its scan_id; no kind is named.
    document = _body(source, '_document')
    assert "('scan_id', '=', self.id)" in document and '.sudo()' not in document


def _py_terms():
    terms = set()
    for path in _COMMON.rglob('*.py'):
        terms.update(re.findall(r"_\('((?:[^'\\]|\\.)*)'\)", path.read_text(encoding='utf-8')))
    return terms


@pytest.mark.parametrize('stack', _STACKS)
def test_spanish_catalog_is_complete_and_has_no_duplicates(stack):
    polib = pytest.importorskip('polib')
    folder = _ROOT / 'stacks' / stack / 'pns_scan' / 'i18n'
    entries = polib.pofile(str(folder / 'es.po'))
    ids = [entry.msgid for entry in entries]
    assert len(ids) == len(set(ids))
    assert all(entry.msgstr for entry in entries)
    missing = _py_terms() - set(ids)
    assert not missing, missing
    assert [path.name for path in folder.glob('*.po')] == ['es.po']
