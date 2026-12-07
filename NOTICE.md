# Third-party notices

`ship` bundles the skills below. Each keeps its own license; the MIT license in [LICENSE](LICENSE)
does not apply to them.

## Adapted from tlc-spec-lean

Bundled until 0.10.0; since 0.11.0 sail owns its plan, build and review stages, adapted from it.

- **Adapted material:** `skills/sail/references/plan.md`, `references/build.md`,
  `references/review.md`, `scripts/check_commit.py`, `scripts/specs.py`, `scripts/validate_plan.py`,
  and the Rules section of `skills/sail/SKILL.md`.
- **Author of the original:** Tech Leads Club, https://github.com/tech-leads-club. Derived by its
  authors from tlc-spec-driven 3.3.0 (Felipe Rodrigues), tlc-plan and tlc-implement.
- **Source:** https://github.com/tech-leads-club/agent-skills/tree/main/packages/skills-catalog/skills/%28development%29/tlc-spec-lean, version 3.3.0
- **License:** CC-BY-4.0, https://creativecommons.org/licenses/by/4.0/. The adapted material keeps it.
- **Changes:** merged into sail's stages and stops; the Assumptions table replaced by sail's
  `assumed:` lines; `Must never` asked once and carried by IF/THEN criteria instead of a table;
  `External behavior` reduced to a verified line under `Sources`; the capture files, the row-by-row
  capture inventory and `Differences from the source` reduced to a design-reference rule;
  `Settled mid-build` folded into `## Answers`; mermaid drawings required only when the path branches
  or moves through states; the fresh reviewer kept for M/L only; `memory.md`'s resume table replaced
  by `sail_next.py`; a live walk and route probes required before validation; added test rules
  (regression tests seen failing first, every combination of a multi-input rule's states, a malformed
  value for a widened sink, unrecognised input for validators, out-of-scope rows tested against a
  criterion); `validate_plan.py` rewritten to the checks the new template needs; `check_commit.py`
  keeps its message check and leaves next steps to `sail_next.py`.

## the-judge

- **Path:** `skills/the-judge/`
- **Author:** Felipe Rodrigues, https://github.com/felipfr
- **Source:** https://github.com/tech-leads-club/agent-skills/tree/main/packages/skills-catalog/skills/%28quality%29/the-judge
- **Version bundled:** 1.4.0
- **License:** CC-BY-4.0, https://creativecommons.org/licenses/by/4.0/
- **Changes:** `disable-model-invocation: true` added to the `SKILL.md` frontmatter, as above.
  `/ship:sail` also runs it before a PR exists and never lets it post; that override lives in
  `skills/sail/SKILL.md`, not in this copy.

## pstack principles

- **Path:** `skills/sail/references/principles/`
- **Author:** Lauren Tan, pstack 0.15.51, https://github.com/cursor/plugins/tree/main/pstack
- **License:** MIT, copy in `skills/sail/references/principles/LICENSE`
- **Files:** `model-the-domain`, `laziness-protocol`, `subtract-before-you-add`, `fix-root-causes`,
  `test-behavior-not-implementation`, `prove-it-works`, `attack-the-premise`, `boundary-discipline`,
  `make-operations-idempotent`, `minimize-reader-load`, each from pstack's `principle-<name>` skill.
- **Changes:** YAML frontmatter removed, since they are read as references, not skills. Text
  otherwise unchanged.
- **Also adapted, no files:** from pstack's poteto-mode, rewritten in `skills/sail/SKILL.md`: the
  goal-first restatement, the evidence-labelled reply style, naming the principle that changed a
  decision, and "no is an acceptable answer".

## Updating a bundled skill

Replace its folder with the new upstream version, re-apply the change listed above, update the
version here, and check that `skills/sail/SKILL.md` still names the right scripts and steps.
tlc-spec-lean is no longer bundled: an upstream release is read for ideas, not synced.
