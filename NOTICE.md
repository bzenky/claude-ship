# Third-party notices

`ship` bundles the skills below. Each keeps its own license; the MIT license in [LICENSE](LICENSE)
does not apply to them.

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
Sail's plan, build and review stages were inspired by tlc-spec-lean by Tech Leads Club
(https://github.com/tech-leads-club). Since 0.14.0 they are rewritten in sail's own words and keep none of its prose
(a word 8-gram check finds under 2% of each reference in the 3.3.0 text), so it is credited here and in
the README, not licensed.
