# wildmeshing project instructions

Start at the **wildmeshing** project root (this directory). Read the
[SIM index](SIM/README.md) and open only the records that fit your task.

- `fTetWild/` is a separate Git checkout. Record its exact revision and dirty
  state when collecting evidence; the parent project folder is not that checkout.
- `fTetwildv6.hdanc` and `fTetwildv7.hdanc` are distinct Houdini assets.
  `hda_v7/` holds unpacked HDA files, and `test_case/` holds a saved scene
  and existing outputs. Verify the exact asset, executable, input, and output
  before drawing conclusions. Existing files are not a fresh validation run.
- If starting a thread in `fTetWild/` rather than the parent folder, explicitly
  point it to `../AGENTS.md` and `../SIM/README.md`. Keep one SIM for the whole
  project; don't copy it into the nested checkout.

SIM records evidence and reusable lessons, not the active work queue or
permission to change acceptance criteria, overwrite outputs, or publish.
