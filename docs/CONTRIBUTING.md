# Contributing to octavia

Every path in this repository is open to pull requests. What decides a change
is the check, which says the same thing on your machine as it does in CI.

It's early: octavia is a design, not yet code. The most useful thing you can
send right now is a case the bridge has to get right — a decision canon
returns, the request it should allow or refuse, and why.

For anything security-related, don't open a public issue. See
[SECURITY.md](../SECURITY.md).

## Getting set up

One clone, no native dependencies beyond a Rust toolchain.
`rust-toolchain.toml` pins the version, so `rustup` fetches the right one by
itself.

```sh
git clone https://github.com/alexsbryan/octavia
cd octavia
cargo test
```

## The gate

| Gate | What it means |
|---|---|
| `cargo fmt --all --check` | rustfmt, on the pinned toolchain |
| `cargo clippy --all-targets -- -D warnings` | no warnings, not a ratchet |
| `cargo test` | the suite |

CI runs the identical set on a clean checkout; it confirms, it is not the
authority.

## What makes a change easy to merge

- **The separation holds.** octavia creates no authority: it never counts a
  vote, invents a holder or issues a permit. A change that decides something
  canon or Eudoxia should decide belongs in that project instead.
- **A test that pins it.** One that fails without your change.
- **The reason, not just the rule.** A commit message that says what the old
  behaviour cost, and cites the file, command or run behind the claim.

## Licensing

octavia is free software under [AGPL-3.0-or-later](../LICENSE) and stays that
way.

Contributions are covered by a **Contributor License Agreement**
([CLA.md](./CLA.md)), the standard Harmony agreement (v1.0). In plain terms:
you keep your copyright, you grant the maintainer a broad license including the
right to offer the project under another license alongside the public AGPL,
and in return the project is guaranteed to stay open source. Everyone signs
the identical document.

You sign once, electronically, the first time you open a pull request: a bot
asks you to reply with a phrase and records the signature against your GitHub
account. If you're contributing as part of your job, use the Entity agreement
in the same file, or have your employer sign it, since your employer may own
the work.

Please don't paste in code you don't have the right to license this way.
