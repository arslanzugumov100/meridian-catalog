# meridian-catalog

> **Кратко.** Объекты СОР/КОР, направления, виды работ, объекты основных средств и балансодержатели. Формы - представления, а не таблицы.

Решения и почему: [docs/decisions.md](docs/decisions.md).

Independent repository. Depends on `meridian-platform==0.1.0`; during local
development the dependency is resolved from the sibling checkout
`../meridian-platform`.

## Diagnostics directions

Table 2.3 of `ДКР перечень направлений и видов ДТОиР 28.11.2025.pdf` is stored
as a two-level classifier:

- `catalog.direction` - 15 diagnostics directions (code `03.NN.00`, name, order);
- `catalog.work_type` - 148 work types with composite key
  `(direction_code, code)`, unit and allowed diagnostics types (ПДО/ЭПБ/БТД).

A work type belongs to exactly one direction, so the request form loads work
types only for the selected direction. Seed data lives in
`src/meridian_catalog/data/directions.json` and is loaded by
`python -m meridian_catalog.bootstrap`.

## Measurement units

Work volume units live in `catalog.measurement_unit` (code, name, short symbol,
order, active flag): km, m, m², m³, pcs, set, t, linear metre, man-hour. A work
type references a unit by code, and `/v1/units` returns the list for the request
form. New units can be added in the admin panel without a migration.

## SOR classifier

The SOR sheet from the diagnostics collection form is stored in
`catalog.sor_code` (3390 unique codes): code, name, hierarchy level, branch,
classifier and object type. The request form uses it as a required dropdown and
validates that the selected code exists.

Seed data lives in `src/meridian_catalog/data/sor.json` and is loaded once by
`python -m meridian_catalog.bootstrap`.

## Objects and balance owners

The fixed-asset register (`Ведомость`) is stored in `catalog.catalog_object`:
full name, short searchable name, inventory number, OKOF code and the balance
holder. Inventory numbers are text, so leading zeros survive. The owner is a
reference row in `catalog.balance_owner`, not a hard-coded enum: today it holds
`makhachkala` (our company) and `gazprom` (the parent company), and more rows
can be added later.

Import is idempotent and upserts by inventory number:

```bash
uv run python -m meridian_catalog.objects_import \
  --file "/path/to/Ведомость.xlsx" \
  --owner-code makhachkala \
  --dry-run
```

The SAP export truncates the first name column at 50 characters; the importer
joins both name columns back into one full name. Rows without an inventory
number are skipped. The short name is generated for search and can be edited
in the admin panel. Search normalizes Latin lookalikes from the SAP export
(`Cклад` is found by `Склад`). If an inventory number already belongs to another
balance holder, the importer reports a conflict and does not move the object.

API:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/v1/sor-codes?q=&limit=` | search SOR codes by code or name, 3 characters minimum |
| `GET` | `/v1/objects?q=&owner_code=&limit=` | search objects |
| `GET` | `/v1/objects/{id}` | object card |
| `GET` | `/v1/balance-owners` | owner choices |

## Run

```bash
uv sync --dev
make run        # port 8011
```

## Test

```bash
make test       # 8 workers
make lint
make typecheck
```

## Docker

The image needs the platform repository as a named build context:

```bash
make build
# equivalent to:
docker build --build-context platform=../meridian-platform -t meridian/catalog:0.1.0 .
```

In CI/CD the platform context comes from a checkout of `meridian-platform`
at the same version.
