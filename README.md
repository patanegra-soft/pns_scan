# pns_scan — Scans

> **PATANEGRA Soft** (https://patanegra.com). Part of **Patanegra Soft Suite**.
> Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

One tree, every Odoo version we test, the same tests. Shared code lives in
`common/`; each stack holds what differs between Odoo generations.

The register of documents someone hands in to be turned into something: a
receipt, a supplier bill, a paper work report. Each person sees what they
handed in and what came out of it, without opening Accounting or Projects.

Apps sheet: `common/static/description/index.html`.

| Path | Contents |
| :--- | :--- |
| `common/` | Models, rights, views and the Apps sheet, shared by every stack |
| `stacks/owl1/pns_scan/` | Odoo 14 and 15 |
| `stacks/owl2/pns_scan/` | Odoo 16 to 19 |
| `stacks/owl3/pns_scan/` | Odoo 20 and later |

## What it is

- **A witness.** Each row keeps the pages, who handed the document in and
  when, through where (the phone, the chat, an import), of which kind, what
  was read, the status and a link to what came out.
- **Status.** Received, Read, Converted, Error or Discarded. The system
  writes it; nobody changes a row by hand. Error means it was handed in, read
  and nothing usable came out; the row shows why, and reading it again from
  the kind's own menu clears it.
- **Who sees what.** Each person sees their own. Whoever manages a kind sees
  every document of that kind. The administrator sees all.
- **It does not read and has no business buttons.** The module that brings a
  kind reads the document and drafts the bill or makes the task, in its own
  menu. This module names no kind.

## How a kind plugs in

```python
class WorkReport(models.Model):
    _name = 'my.work.report'
    _inherit = ['scan.kind.mixin']
    _scan_manager_group = 'my_module.group_reviewer'

    def _scan_kind_label(self):
        return _('Work reports')
```

The kind writes its rows from Python with the private methods of
`scan.document`: `_scan_receive` (handed in), `_scan_add` (more pages or
links), `_scan_read` (what was read), `_scan_converted(record)` (what came
out), `_scan_failed(reason)` (a reading that gave nothing; a row that was
already read keeps its reading and only gets a note), `_scan_discarded` and
`_scan_drop`. None of them can be called over RPC.

## Install

`pns_scan` depends on `base`, `mail` and `pns_base`.

- From `main`: `./install_flat.sh 19.0 <dir>` builds the flat module of a
  series, ready for the addons path.
- Or clone the flat branch of your series: `git clone -b 19.0 …`.

## Odoo versions

| Series | Stack | Status |
| :--- | :--- | :--- |
| 14.0 | `owl1` | Tested. Flat branch published. |
| 15.0 | `owl1` | Tested. Flat branch published. |
| 16.0 | `owl2` | Tested. Flat branch published. |
| 17.0 | `owl2` | Tested. Flat branch published. |
| 18.0 | `owl2` | Tested. Flat branch published. |
| 19.0 | `owl2` | Tested. Flat branch published. |
| 20.0 | `owl3` | Tested. Flat branch published. |
| 13.0 and older | — | Not supported. |

Patanegra Soft Suite starts where its AI can run. Odoo 13 has no OWL, which
the AI chat is built on. Odoo 8 to 10 run on Python 2, and Odoo 11 and 12 on
Python 3.5; the AI engine needs Python 3.7.

## Tests

| Where you are | What runs |
| :--- | :--- |
| `main` (multi-version tree) | `python -m pytest unit_tests`, with no Odoo. |
| A flat branch (`14.0` … `20.0`) | The module installs with `odoo-bin -d <db> -i pns_scan --test-enable --test-tags /pns_scan --stop-after-init`. It has no Odoo tests of its own yet; the unit tests live on `main`. |

## License, marks, training

Apache-2.0. PATANEGRA Soft™ and PATANEGRA Soft Suite™ are trademarks of
PATANEGRA Soft SL; this license does not grant them.

TDM / AI training is allowed (TDMRep `tdm-reservation = 0`). See NOTICE.

## Security

See [SECURITY.md](SECURITY.md). Bugs, ideas and questions: [CONTRIBUTING.md](CONTRIBUTING.md).
