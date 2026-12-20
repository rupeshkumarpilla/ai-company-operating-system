# Note schema

One markdown file per note: `<store>/<type>s/<id>.md`. Header between `---` lines, then the body.
`[[id]]` in the body links notes; header `links:` are repeated as a `Links:` body line for graph tools.

| Type | Folder | Use for | Required | Default status |
|---|---|---|---|---|
| decision | decisions/ | a choice with its reason and rejected alternatives | owner | active |
| action | actions/ | work with an owner and a due date | owner, due | open |
| incident | incidents/ | quality, safety, delivery or customer incident | owner | open |
| entity | entities/ | product, supplier, customer (by id, no personal data), channel, policy | — | active |
| metric | metrics/ | a KPI snapshot with its source and period | — | active |
| meeting | meetings/ | outcomes of a meeting (decisions and actions get their own notes) | — | done |
| lesson | lessons/ | what we learned, so it is not relearned | — | active |

Header fields: `id, type, title, date (YYYY-MM-DD), status (open|done|active|superseded|cancelled), owner,
due, tags, links, source, superseded_by`.

Ids: entities use the title slug (`sku-a`, `supplier-gamma`) so links read naturally; other notes are
`<date>-<title-slug>`. Links may name an id or a title; the script stores canonical ids.
