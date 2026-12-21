# octavia

octavia is a thin bridge: canon decides what a group decided; Eudoxia decides
what those decisions let happen at a door; octavia reads canon's decisions and
hands Eudoxia plain decided facts, and serves a page's governance view.

Keep the separation:

- **octavia creates no authority.** It never counts a vote, invents a holder,
  widens a scope or issues a permit. A gap in canon's answer is passed on as a
  gap, never filled.
- **Eudoxia depends on no canon crate.** Only octavia links both. Never add a
  canon type to Eudoxia's inputs to save a translation here.
- **Interpretation stays canon's, the use decision stays Eudoxia's.** Do not
  re-implement a ratifier, a scope rule or a role check in this crate; no rule
  may recognize a role by a hard-coded name.
- **A governance view grants nothing.** It explains; it is never evidence for
  a use. The view and the facts cite the same decision.

Work tests first: name the contract, write a counterexample, watch it fail,
then make it pass. Cite, don't recall: a claim in a commit body or comment
cites a file and line, a command or a run.

Checks: `cargo fmt --all --check`, `cargo clippy --all-targets -- -D warnings`,
`cargo test`. Commit messages carry no assistant attribution.
