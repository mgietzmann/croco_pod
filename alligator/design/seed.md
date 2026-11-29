# seed

**Status:** implemented

## Table of Contents

- [seed](#seed)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Background](#background)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Interface](#interface)
    - [Behaviour](#behaviour)
    - [Result](#result)

## Purpose

Create a new CROCO configuration folder that holds only the files a configuration owns. Everything else
comes from the CROCO source at compile time.

## Scope

Covers creating the folder and its `.gitignore`.

Does not cover:
- choosing the case, grid, MPI layout or run length: done by hand in the copied files afterwards;
- compiling: `jobcomp`;
- where `jobcomp` finds the source (`CROCO_SRC`): the image, see [Dockerfile](../../Dockerfile);
- arm64 compiler flags: see [CLAUDE.md](../../CLAUDE.md#gotchas-already-handled--dont-fix-these-back);
- input files (grid, forcing, boundaries): croco_pytools.

## Background

`jobcomp` builds `Compile/` in two layers:

```
$CROCO_SRC/*.F *.F90 *.h  (+ MUSTANG, PISCES, OBSTRUCTION, ...)   ->  Compile/
./*.F ./*.F90 ./*.h        (the config folder)                      ->  Compile/   (overwrites)
```

So a configuration needs a local copy only of the files it changes. Any other local copy silently
replaces the source file of the same name, including after CROCO is upgraded.

## Decisions

- Chose copying four files over `create_config.bash`'s full copy, because `jobcomp` pulls the rest from
  the source and extra local copies override it silently.
- Chose byte-for-byte copies over patching `jobcomp`, because the source path comes from `CROCO_SRC` in
  the image; the tool does one job.
- Chose no case selection, because which case, which keys and which parameters are model choices made by
  hand.
- Chose an explicit `croco.in` suffix over deriving it from the case key, because they don't map 1:1
  (`SINGLE_COLUMN` has five `croco.in.*` files; `MOVING_BATHY` is `croco.in.MovBat`).
- Chose a whitelist `.gitignore` over listing build outputs, because what `jobcomp` and a run leave
  behind depends on the CPP keys. Cost: a new kind of file to keep must be added explicitly.
- Chose refusing an existing folder over overwriting, because a configuration folder holds edits.

## Design

### Interface

```python
alligator.seed.seed_config(dest, croco_in=None) -> dict[pathlib.Path, pathlib.Path]
```

| Argument | Meaning |
|---|---|
| `dest` | folder to create; must not exist |
| `croco_in` | suffix of `$CROCO_DIR/TEST_CASES/croco.in.<suffix>`; `None` = `$CROCO_DIR/OCEAN/croco.in` |

Returns `{copied file: its source}`. CLI: `croco-seed DEST [--croco-in SUFFIX]` (`alligator/cli/seed.py`),
which prints that mapping.

### Behaviour

1. Fail if `dest` exists, its parent folder does not, `$CROCO_DIR` is unset, or a source file (including
   the requested `croco.in`) is missing.
2. Copy unchanged:

   | From | To |
   |---|---|
   | `$CROCO_DIR/OCEAN/cppdefs.h` | `cppdefs.h` |
   | `$CROCO_DIR/OCEAN/param.h` | `param.h` |
   | `$CROCO_DIR/OCEAN/jobcomp` | `jobcomp` (executable) |
   | `TEST_CASES/croco.in.<suffix>` or `OCEAN/croco.in` | `croco.in` |

3. Write `.gitignore`:

   ```
   *
   !.gitignore
   !jobcomp
   !*.h
   !*.F
   !*.F90
   !*.in
   !*.md
   !*.py
   ```

   `*` also ignores subfolders, so `Compile/` stays out although it holds `*.F` and `*.h`. Local source
   overrides are tracked. Anything else is kept with `!<name>` or `git add -f`; `git status --ignored`
   shows what is left out.
4. On any failure, leave nothing behind.

### Result

```
dest/
├── .gitignore
├── cppdefs.h
├── croco.in
├── jobcomp
└── param.h
```
