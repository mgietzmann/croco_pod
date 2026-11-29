# alligator design

Every alligator module, and its `bin/croco-<tool>` wrapper, starts as a design doc in this folder.

| Standard | Covers |
|---|---|
| [standards/Design-docs.md](standards/Design-docs.md) | how design docs are written (sections, status, rules) |
| [standards/Code.md](standards/Code.md) | how alligator code is written |
| [standards/Tests.md](standards/Tests.md) | how alligator code is tested |

## Process

1. **Earn a place.** A tool is proposed only after the same job has been needed twice.
2. **Design.** Write `<module>.md`, status `drafted`.
3. **Review.** The user reads it; it is revised until agreed, then committed. A committed design is an
   agreed design.
4. **Code.** Status `under implementation`. Build exactly what the doc says; anything it didn't cover goes
   back into the doc first.
5. **Done.** Status `implemented`. Verification results go in the commit message or PR, not the doc.
6. **Change.** Edit the doc (status `changed`), review, commit, then code.

## Glossary

Terms coined for alligator, defined once here and used identically everywhere.

| Term | Meaning |
|---|---|
| configuration | a folder that `jobcomp` compiles and `croco` runs in: `cppdefs.h`, `param.h`, `jobcomp`, `croco.in`, plus any local source overrides |
