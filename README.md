# octavia

A thin bridge that reads what a group decided and hands the locks plain facts.

Use it when your app or page keeps a group's record in canon and needs Eudoxia
to decide uses at a door: whether Kim may set the shared printer to 240 °C,
given everything the house has agreed.

Calvino's Octavia is a city strung on a net between two mountains, over a
long drop. This one hangs between two crates that never touch:

- [**canon**](https://github.com/alexsbryan/canon) decides what a group decided.
- [**Eudoxia**](https://github.com/alexsbryan/eudoxia) decides what those decisions let happen at a door.
- **octavia** carries canon's decisions across to Eudoxia as plain facts, and
  shows a page how each decision came about.

Eudoxia compiles and tests with no canon crate in sight. Only octavia knows
both, which keeps each of them free to change.

## Install

Rust 1.95 or later.

```toml
[dependencies]
octavia = { git = "https://github.com/alexsbryan/octavia" }
serde_json = "1" # the example writes its acts as JSON
```

Your Cargo.lock pins the commit. canon and Eudoxia come through octavia, at the
revs it was tested with: `octavia::canon_core`, `octavia::canon_institution`
and `octavia::eudoxia`, with Eudoxia's group types (settings, `Use`,
`Decision`, the door's walk) in `octavia::group`. Depend on neither yourself:
a second canon is a second `Act` type, and octavia will not take its acts.

## Example

A house of two that decides by majority. Kim proposes an operators job on the
printer and a seat in it for herself; Bo agrees to both. Bo also proposes a
200 °C cap, which Kim has not answered.

```rust
use octavia::Governance;
use octavia::canon_core::{Act, ActKind};
use octavia::canon_institution::group::Outcome;
use octavia::group::{
    Amount, Asked, Decision, Declared, Job, Limit, Offer, Seat, Setting, Slice, Starts, Takes,
    ThingId, Use, Value, Who, check_facts,
};
use serde_json::{Value as Json, json};

// Acts as canon holds them; a real app reads these from the group's log.
let act = |v: Json, at: i64, by: &str| Act::new(serde_json::from_value::<ActKind>(v).unwrap(), at, by);
let propose = |value: Value, at: i64, by: &str| {
    act(json!({"op": "assert", "text": Setting { scope: None, value }.text()}), at, by)
};
let yes = |to: &Act, at: i64| {
    let v = json!({"op": "position", "about": to.id.to_string(), "pull": "toward", "because": ""});
    act(v, at, "human:bo")
};
let join = |who: &str| act(json!({"op": "grant", "holder": who, "scope": "house"}), 1, "house:h");
let majority = json!({"op": "ratification", "text": "Most of us agree.", "rule": {"rule": "majority"}});

let printer = ThingId("printer".into());
let set = "set_temperature".to_string();
let celsius = |value| Amount { value, unit: "celsius".into() };
let job = Job { thing: Some(printer.clone()), name: "operators".into(), may: [set.clone()].into(),
                starts: Starts::OnDecision, takes: Takes::Held };
let job = propose(Value::Job(job), 1100, "human:kim");
let seat = propose(Value::Seat(Seat { job: job.id.to_string(), member: "kim".into() }), 1200, "human:kim");
let cap = Limit { thing: Some(printer.clone()), most: [(set.clone(), celsius(200))].into(), ..Limit::default() };
let cap = propose(Value::Limit(cap), 1300, "human:bo");
let record = Slice {
    members: vec![join("house:h"), join("human:kim"), join("human:bo")],
    acts: vec![act(majority, 1000, "human:kim"), job.clone(), yes(&job, 1150), seat.clone(), yes(&seat, 1250), cap],
    complete: true,
    unsure: vec![],
    withheld: vec![], // every act here was read
    holds: false,
};

// What the record decided, now. May Kim set the printer to 240 °C, where its owner allows up to 260?
let facts = octavia::facts(&record, 2000);
let most = Declared::Amount { unit: "celsius".into(), most: Some(260) };
let offer = Offer { thing: printer.clone(), at_once: None, guests: false, ops: [(set.clone(), most)].into() };
let asked = Asked { op: set, amount: Some(celsius(240)), key: None };
let kim = Use { who: Who::Member("kim".into()), thing: printer, jobs: vec![], op: Some(asked) };
let answer = check_facts(&facts, &offer, &kim);
let Decision::Permit { witness, .. } = &answer else { panic!("{answer:?}") };
println!("yes, on seat {}", witness[0].seat);

// What is still open, and on whom it waits.
for reading in Governance::of(&record, 2000).readings() {
    for filed in &reading.filings {
        if let Outcome::Waiting(pending) = &filed.decision.outcome {
            println!("{} waits on {:?}", filed.act.id, pending.unanswered);
        }
    }
}
```

It prints a yes on Kim's seat, then Bo's cap waiting on Kim. The cap binds
nothing until it is agreed, so 240 °C passes. `cargo test` runs this example.

## What you get back

- **Facts.** `octavia::facts(&record, at)` reads each alternative the record
  leaves open: one, unless an entry could name either of two acts
  (`Slice::unsure`). From a carrier's record, take the slice from
  `group::read(&record, &learned, caution)`: it carries what the reader can't
  read (`Slice::withheld`) and whether a part missing holds the house
  (`Slice::holds`), so the facts wait on them as the fold does. `facts.alternatives` holds every setting in each, in force
  or not; `facts.decided` says from when each was in force and whose yes it
  has; `facts.recheck` is the next moment the same record can read otherwise.
- **The answer and its warrant.** `check_facts` (or `check_lend_facts`, under a
  lend's terms) answers one use: `Permit` with the seats it rests on,
  `Refused` with a reason, or `Unknown`. Where a lend needs the group's
  approval, `Permit.by` names it by act, and the door's `door::Answer::Yes.by`
  names the same one: an approval held in every reading. Readings that
  disagree answer `Unknown`, never yes.
- **A decision kept.** `group::replay::decide(By::Facts, …)` answers a door
  and keeps the decision with each record's digest; `replay::replay` gives the
  same verdict from those bytes alone, read the same way, or none at all.
- **The governance view.** `Governance::of(&record, at).readings()` is canon's
  own reading of each alternative: every filing and how it stands (agreed,
  waiting on whom and until when, refused and by whom), the procedures in
  force, the rooms given and taken back. A page explains with it; it grants
  nothing.

## What it will not do

octavia creates no authority. It never counts a vote, invents a holder or
issues a permit. If canon has no answer, octavia passes on the gap rather
than filling it. The governance view it serves (pending motions, votes,
objections, deadlines, what it would take to carry) explains a decision and
opens nothing; only Eudoxia, on the trusted path, decides a use.

Nobody is in charge of the net. That is the point of the net.

## On a page

`wasm/build.sh` builds `octavia::group` for a page: a WebAssembly module and
the same engine as plain JavaScript, for a page that may run no WebAssembly,
both held to the same test vectors. A page gets the group's answers as JSON,
with no server to ask.

## Working on it

- `cargo test` runs the suites and the example above.
- `python3 scripts/check_frozen.py` checks the frozen test vectors byte for byte.
- `python3 scripts/check_plants.py` plants a fault in each guarded line your
  change can reach (its file changed since origin/main, or Eudoxia's rev in
  Cargo.lock moved) and expects its named test to catch it; `--all` plants
  every one, for a release.

`python3 scripts/check.py` runs all three with rustfmt and clippy.
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) says how a record becomes facts.

## License

[AGPL-3.0-or-later](LICENSE). Contributions are under a
[CLA](docs/CLA.md); see [CONTRIBUTING](docs/CONTRIBUTING.md).
