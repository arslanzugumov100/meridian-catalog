# meridian-catalog

> **Кратко.** Объекты СОР/КОР, направления, виды работ и правила года. Формы — представления, а не таблицы.

Directions, work types, objects (SOR/COR) and yearly rules.

Independent repository. Depends on `meridian-platform==0.1.0`; during local
development the dependency is resolved from the sibling checkout
`../meridian-platform`.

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
