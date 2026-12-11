# Reinstall empyre into jam's venv (install failed: stale module)

Status: superseded. The bring-up now runs as zoid6 through the staged-wheel deploy (zoid6.venv, dist-wheels). See zoid6 handbook/INSTALL.md section 3a (the staged-wheel route).

## The failure

`empyre --install` run by jam fails with:

    ImportError: cannot import name 'ironworks_seed' from 'empyre.town'

Cause: jam's installed copy (`/home/jam/.venv/.../empyre/bank_install.py`) is older. It imports `empyre.town.ironworks_seed`,
which moved to `empyre.town.ironworks.seed`. The repo is already fixed (commit 17109a4 and later), so only the installed copy
is stale.

## Verified

- `make build` in the repo writes a wheel with the fixed import: `dist/empyre-0.0.1.dev202612101246-py3-none-any.whl`.
  `bank_install.py` in the wheel imports `empyre.town.ironworks`, and no `town/ironworks_seed.py` is present.

## Steps for jam

    cd /home/opencode/data/work/empyre
    make build
    sudo /home/jam/.venv/bin/python -m pip install --force-reinstall --no-deps dist/empyre-0.0.1.dev202612101246-py3-none-any.whl

Use the wheel from the latest `make build` (its name carries the build timestamp). Then check:

    /home/jam/.venv/bin/python -c "import empyre.bank_install as b; print(b.__file__)"
    grep -n "ironworks" /home/jam/.venv/lib64/python3.12/site-packages/empyre/bank_install.py | head -2

Expected: the grep shows `from empyre.town.ironworks import seed`. Then rerun `empyre --install`.

## Checklist

- [ ] `make build` in the repo.
- [ ] Reinstall the wheel into `/home/jam/.venv` with `sudo`.
- [ ] Confirm `bank_install.py` in jam's site-packages imports `empyre.town.ironworks`.
- [ ] Rerun `empyre --install` and confirm it completes.
