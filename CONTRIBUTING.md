# Contributing

Thanks for helping make AI-designed prints less spaghetti and more success. Everyone is welcome: makers, Blender wizards, slicer tinkerers and people who just found a typo.

By taking part you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Ground rules

- **`main` is protected.** No one pushes to it directly. Every change, including the maintainer's, lands through a pull request with at least one approving review from a code owner.
- **Keep it brand-neutral.** This is a community skill. Shop names, logos and personal defaults belong in your own fork or local copy, not in `main`.
- **Real prints beat theory.** If you change a print rule (a clearance, a wall thickness, a speed), say what printer, nozzle and material you tested it on, and what happened.

## Ways to contribute

| You have... | Do this |
|---|---|
| A print that failed because of a rule in the skill | Open a **Print lesson** issue with photos, printer, material and slicer settings |
| A printer we don't list | Add a row to the printer table in `SKILL.md` section 0 (build volume from the manufacturer's spec page, linked in the PR) |
| A better modeling technique | Open a PR that updates `SKILL.md` and, if it's code, `scripts/print3d_helpers.py` |
| A bug in the helpers | Open a **Bug report** issue, or a PR with the fix and a way to reproduce it |
| A design idea the skill handles badly | Open a **Design request** issue with the prompt you used and what came out |

## Development workflow

1. **Fork** the repo and create a branch from `main`: `git checkout -b fix/hinge-clearance`.
2. **Make your change.** Keep `SKILL.md` concise: it is loaded into Claude's context every time the skill runs, so every line costs tokens. Prefer one clear rule over three paragraphs.
3. **Test it.**
   - Helper changes: run the example end to end. It must print `ALL PASS`.
     ```bash
     python plugins/3d-print-design/skills/print-design/examples/tapered_planter.py --mark "Test"
     ```
   - Skill changes: install your branch locally and try a real prompt.
     ```bash
     claude plugin marketplace add ./      # from your clone
     claude plugin install 3d-print-design@claude-3d-print-design
     ```
   - Manifests: `claude plugin validate .` must pass.
4. **Open a pull request** against `main` and fill in the template. CI checks the JSON manifests, the skill frontmatter and the Python syntax.
5. A code owner reviews it. Address the feedback, keep the conversation resolved, and it gets merged.

## Style

- Dimensions are in **mm**, always.
- Python: standard library first, functions documented with a docstring, no new dependencies without discussion.
- Markdown: short sentences, tables for numbers, no marketing copy in `SKILL.md`.
- Commit messages: imperative mood ("Add Ender-3 V3 build volume", not "Added stuff").

## Versioning

We use [semantic versioning](https://semver.org) in `plugin.json`. Maintainers bump the version when releasing. Contributors don't need to.

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
