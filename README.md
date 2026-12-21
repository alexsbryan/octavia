# octavia

A thin bridge that reads what a group decided and hands the locks plain facts.

Calvino's Octavia is a city strung on a net between two mountains, over a
long drop. This one hangs between two crates that never touch:

- [**canon**](https://github.com/alexsbryan/canon) decides what a group decided.
- [**Eudoxia**](https://github.com/alexsbryan/eudoxia) decides what those decisions let happen at a door.
- **octavia** carries canon's decisions across to Eudoxia as plain facts, and
  shows a page how each decision came about.

Eudoxia compiles and tests with no canon crate in sight. Only octavia knows
both, which keeps each of them free to change.

## What it will not do

octavia creates no authority. It never counts a vote, invents a holder or
issues a permit. If canon has no answer, octavia passes on the gap rather
than filling it. The governance view it serves (pending motions, votes,
objections, deadlines, what it would take to carry) explains a decision and
opens nothing; only Eudoxia, on the trusted path, decides a use.

Nobody is in charge of the net. That is the point of the net.

## Status

Early. `octavia::facts` reads each alternative a record leaves open with
canon, hands Eudoxia the filings canon decided, and returns the facts a use
is judged on. `Governance` serves canon's own reading of each alternative
for a page to explain. When the alternatives disagree on who holds a seat,
octavia never merges them into one seat.

`octavia::group` holds the record layer Eudoxia once carried: `fold` reads a
carrier's record into a `GroupState`, `facts_of` turns that into Eudoxia's
facts, and `group_json` answers a page in JSON. `octavia::canon` is the canon
profile, which turns a canon log into the basis Eudoxia judges with. Both
moved here from Eudoxia with their behaviour kept. Their frozen vectors moved
too, checked byte for byte by `scripts/check_frozen.py`
(`tests/conformance/SOURCE`). `wasm/` builds `group_json` for a page that may run no WebAssembly
(`wasm/build.sh`: the wasm and its plain JavaScript, each held to the frozen
group vectors). `scripts/check_plants.py` plants a fault in
each guarded line, here or in the Eudoxia sources cargo resolved, and expects
the named test to catch it.

## License

[AGPL-3.0-or-later](LICENSE). Contributions are under a
[CLA](docs/CLA.md); see [CONTRIBUTING](docs/CONTRIBUTING.md).
