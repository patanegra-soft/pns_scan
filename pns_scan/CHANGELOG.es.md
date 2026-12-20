# Registro de cambios

Qué cambia para quien usa este módulo, una sección por versión publicada, la más reciente primero. El encabezado es la etiqueta de git. Traducción de `CHANGELOG.md`; si difieren, manda el inglés.

## owl1-1.0.11_owl2-1.0.11_owl3-1.0.11 (2026-12-14)

- Odoo 15 instala la versión de Odoo 14 del módulo con su propio manifiesto (los assets en el manifiesto), y así sus pantallas funcionan allí.

## owl1-1.0.10_owl2-1.0.10_owl3-1.0.10 (2026-12-11)

- Un documento que no se pudo leer sale en Error con el motivo; leerlo otra vez desde su propio menú lo quita.

## owl1-1.0.9_owl2-1.0.9_owl3-1.0.9 (2026-12-11)

- Primera versión, para Odoo 14.0 a 20.0. Una app Escaneos donde cada persona ve los documentos que entregó (un ticket, una factura, un parte en papel), con las páginas, el estado y un botón a lo que salió de cada uno.
- Quien gestiona un tipo de documento ve todos los de ese tipo; el administrador los ve todos.
- Las fotos se guardan en pequeño al llegar, y el pin del mapa de dónde se tomó un documento queda junto a sus páginas. Otros módulos enchufan sus propios tipos de documento.
