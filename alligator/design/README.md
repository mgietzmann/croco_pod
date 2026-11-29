# alligator design specs

Every alligator module (and its `bin/` CLI wrapper, if any) starts as a spec in this folder.
Code is written only after the spec has been reviewed and approved.

## Process

1. **Earn a place.** A tool is proposed only after the same check or plot has been needed in two places.
2. **Spec.** Write `design/<module>.md` from the template below. Status: `draft`.
3. **Review.** The user reads it, comments, and the spec is revised until approved. Status: `approved`.
4. **Code.** Implement exactly what the spec says. Anything the spec didn't cover goes back to the spec first.
5. **Verify.** Run the checks listed in the spec on real output; record the results in the spec. Status: `done`.
6. **Change.** Later changes follow the same order: edit the spec, review, then code.

## Template

```markdown
# <module name>

Status: draft | approved | done

## Purpose
What question it answers, and the two (or more) places that needed it.

## Interface
Python functions (signature, arguments, return values) and the CLI command, if any, with options.

## Behaviour
What it computes and how, including units, conventions and edge cases (NaN, missing variables, MPI-split files).

## Out of scope
What it deliberately does not do.

## Verification
How we check it is right: which real output, which numbers we expect, what it should agree with
(e.g. an older per-folder script). Results recorded here after the run.
```
