# octavia — how a record becomes facts

octavia reads a group's record with canon and hands Eudoxia the facts a use is
judged on. Everything here moved from Eudoxia with its behaviour kept; what a
setting means, and how a use is judged on facts, stays Eudoxia's.

`octavia::facts` reads each alternative a record (a `Slice`) leaves open with
canon, hands Eudoxia the filings canon decided, and returns the facts a use is
judged on, with what the record's reader withheld (`Slice::withheld`,
`Slice::holds`) unknown as the fold holds it. Over the slice `group::read`
gives, it and `facts_of` of the fold agree on every unknown and all but the
evidence, which digests acts here and the record's entries there, for every
svrngs reader case and every frozen vector (`tests/group_commands.rs`,
`tests/group.rs`). `Governance` serves canon's own reading of each alternative for a
page to explain. When the alternatives disagree on who holds a seat, octavia
never merges them into one seat (`tests/promise.rs`).

`octavia::group` holds the record layer Eudoxia once carried: `fold` reads a
carrier's record into a `GroupState`, `facts_of` turns that into Eudoxia's
facts, and `group_json` answers a page in JSON. `octavia::canon` is the canon
profile, which turns a canon log into the basis Eudoxia judges with.

The canon profile (`octavia::canon`) calls canon's pinned interpreter. It receives held
original Acts before lossy short-ID Log construction, validates their native IDs,
rejects conflicting content/signature variants and preserves canon-produced full
canonical SHA-256 pins. Explicit operational mappings and authenticated identities
select allowed carriers; canon is not recreated as a second ratifier here.

`octavia::group` is the one answer about a group's settings
for every surface: the lending computer's door, the Group rules page and an app
the group lets ask. Pure functions. `fold` reads a group's raw `Record`
(the group, the `app` a Group rules entry carries, its entries past admission as
svrngs hands an app, who stood when as spans, and the gaps a carrier knows) once,
at a clock, with what the reader `Learned` before (each writer's newest entry,
who wrote rules, each fork seen with its lines whole, so a copy dropping one
branch is read with it put back and the fork told again), into a `GroupState`
and what to learn next; `read` is its first step, the `Slice` canon reads
with what the reader knows beyond its acts: each rules entry this build can't
read where the rules hold a command approval (`withheld`), and whether a part
known missing holds the house with no act counted (`holds`); `walk` answers a
request for every authority a lend needs; `check` answers one `Use` by the same walk; `layers` says the owner's
layer and the group's for a thing.
`fold_kept` folds and keeps what it read (`Folded`); `advance` reads a record
on from it where only entries of other apps were appended since (none
correcting, none by an actor a gap names, none a lost newest entry back) and
the clock is before its recheck, hashing only the new entries into the same
evidence digest, and answers exactly as `fold` of the whole record would
(`tests/group.rs`, every vector with entries appended); it declines the rest.
The recheck is the first moment anything read could change with nothing more
written: an act dated ahead, a proposal's or a room grant's wait ending, a
value's own `until`, and the second after a term of a place or a room, so a
fold kept before a room lapses is never gone on from past it.
`judged_at` is the clock to fold at, for every surface alike: the later of the
reader's clock and the newest entry's time, at most `AHEAD_SECS` (300 s) on. A
writer times an entry past the newest it holds, so one written in a busy second
is ahead of every clock; one further out moves nothing and is set aside.

`read_entries` turns the record into canon's acts by first key: membership
becomes the group's grants; an entry speaks for its writer's first key, or, in
older records, the one person of that name joined by its time; an act naming
another by the id a page before keys made from names names the one thing it
can, and two make it unsure under each reading; a correction is its writer's
undoing at its time; a fork told whole is two readings, any other makes each act
from it on maybe absent (`tests/conformance/record.json`: 142 records svrngs's
own door tests handed its door at 052c72d04, with each part the door said).

One proposal carries one typed setting (a limit, a job, a seat, jobs that
grant only together, a command, a sanction, a repair or a ladder) in its own text, so a yes to its id is a yes to exactly
it. Its writer may also place it, in the same second, in the room its words
name (canon's `scoped`), so canon's own group reader, canon-institution, reads
it in that room; one placed elsewhere is set aside with its placement, so a
writer voids only their own setting, and an unplaced setting reads by its words,
as every record before placing did. A command counts only when its lender
first placed it in the commands room alone: placed in two rooms in that first
second, it is in no one room and is words. It is decided by canon under the procedure adopted for its own
scope before it was filed, as the record stood at each moment: settled once,
never reopened.
Who holds a room inside the house is canon-institution's reading of each grant
and withdrawal of it, handed every procedure in force and who belongs; canon
puts it to the room that made it (`Scope::given_by`: the room above, never the
room's own), so the group asks no second decider: one member holding the house
gives or takes back no room alone. A room taken back is decided by the deepest procedure covering
it until it adopts another, so a procedure its holders adopted never lets any
one member act alone there (`tests/rooms.rs`). Each reading's
`View::rooms` says every grant and withdrawal canon admitted, whose, from
when and, for a term, until when; each holder canon stopped counting when
they left the house; and each grant turned down, with who turned it down and
why, as a proposal's refusal says it (the nos that stood when it was refused,
never one said after); and each still waiting, with who could still stop it
under the procedure of the room that decides it, both ways (`Stops`: the nos
canon would refuse it on now, and the nos after which it can no longer pass
whatever the rest say; each how many more, each with a reason, and whose no
can be one), so a page names a room's holders from the state, never
asking canon itself. `canon_institution::asked` binds each proposal to its
filing time. `Decision::first_refusal` supplies the first refused requirement
in decision order. The group identifies the nos that stood at that instant.
Let back in, they hold the house again, not its rooms,
until a room is given again.
A grant of the house itself is a join: the house deciding by its own
procedure to let someone in. `View::rooms` says it the same way (asked with
its stops, given, or turned down with its nos), but the fold never counts it
toward who belongs: membership moves only by a member act, so a join given is
the house's answer for whoever carries a person in, never the carrying.
A sanction is a setting on one member for one adopted rule, on one thing: a
word, a lower most or a pause, every step past a word ending on its own
`until`. It states when the breach happened (`breach`), the group's decided
fact; one for a breach after it was put is words (`BreachLater`). A repair and
a ladder are settings too; the engine holds no ladder of its own. A sanction
agreed is held to the ladder in force before it was filed: canon's own `ladder`
counts that member's sanctions (conflicts) and repairs (support) on the cited
rule and every wording it replaced, of those in force strictly before the
breach. So the next rung answers a new breach after a sanction, never a second
decision on the same one. One harder or longer than the rung that count reaches
never comes into force (`Harsher`, with what it counted, the ladder and the rung
for a page); with no ladder in force it is said, never enforced
(`Standing::Said`). A setting past
its `until` has lapsed, and its end feeds `recheck`. A repair resets the count
and ends nothing. The door refuses with `Part::Sanction` only where the lend
gives the group `Kind::Sanction` or its owner said yes to the act, and `check`
refuses the same use with `Reason::Sanctioned` (`tests/sanctions.rs`).
Of the room a change is placed in and the room of what it ends, the higher
decides, as canon's `Scope::over` says. A removal its author places, in the
same second, in a room above its target's is decided there alone; the house's
own room, `house`, is the group's main one, above every other. One placed below
or beside what it ends is set aside with its placement, as canon refuses it. A
replacement put below a setting it replaces is decided by that setting's room,
so a room never ends the main room's rule on its own say; the main room has an
electorate here (who belongs), so it decides as canon-core does, where
canon-institution, lacking one, refuses. A limit may state its own `until`, a
ruling's, and lapses there as a sanction does (`tests/disputes.rs`).
Which answers count is canon's: the fold hands it every answer and takes its
count, none dated before its proposal and every one from its second (the state
shows only those, as canon keeps that rule private); a writer's same
proposal filed again while the first is open is one submission. The state holds
every proposal (each setting, each removal, each rule in prose, each change of
how the group decides, `Adopts`) in one shape: its words, its state, whom it
waits on and whose yes carries it (`needs`), and each answer canon counts with
its writer, reason and, where an entry was written on another's computer, whose
(`via`). Every reading of an unsure record is judged; a proposal they hold
differently is `Unsure`, and a use they answer differently is
`Unknown(Unsure)`, as is one they all let in under different limits: at the
door and on the page alike, a reading in doubt is never a yes. A yes names its
warrant, held in every reading: where the lend requires the group, an approval
every reading lets it in on, cited by act (`Decision::Permit.by`), else the same
seats in every reading; approvals in the same words that each stand in a
different reading warrant nothing (`tests/promise.rs`). `GroupState::evidence` digests the record whole with what
was learned, so equal digests mean equal states at the same moment.


`facts_of` turns a `GroupState` into Eudoxia's `Facts`; `check`, `check_lend`,
`layers`, `walk` and the door here are Eudoxia's over those facts. The walk is
Eudoxia's: its rules are described in Eudoxia's docs/ARCHITECTURE.md, and the
suites here (`tests/access.rs`, `tests/group_rbac.rs` and the rest) witness
them on folded records. `group_json` is them over JSON.

`replay::decide` keeps a door decision: each record by the SHA-256 of its
bytes, the reader's memory and caution, and `By` which path read it into
facts, the fold or `octavia::facts`. `replay::replay` reads the same bytes the
same way and must reach the kernel's judgment kept; other bytes, or the other
path (whose evidence differs), give no verdict. Both paths decide every
generated history's door alike and replay it (`tests/group_sweep.rs`).

Beside the plain model, the sweep reads each room of every generated record and
playground story with canon-institution's `interpret`, from the starting
agreement its `adopted` builds, over the record less what the fold set aside,
and again with every setting's placement gone, as older records hold it;
where the two part it names a reason from a closed list, each checked on the
record (`tests/sweep/institution.rs`, `Apart`).
`tests/conformance/group.json` (frozen, `tests/conformance/SOURCE`) holds the vectors every surface reproduces: the
418 cases on which the lean engine and the judgment it replaced (removed after
26c802d) answered alike on frozen inputs, and, in its `provenance`, how many
agreed, which differ by design and why, and what could not be carried over.

## Builds and gates

The frozen vectors moved here from Eudoxia with the code, and
`scripts/check_frozen.py` checks them byte for byte against the digests
`tests/conformance/SOURCE` pins. `wasm/` builds `group_json` for a page that
may run no WebAssembly: `wasm/build.sh` writes the wasm and its plain
JavaScript, and holds each to the frozen group vectors.
`scripts/check_plants.py` plants a fault in each guarded line, here or in the
Eudoxia sources cargo resolved, and expects the named test to catch it. By
default it runs only the plants a change can reach: those sited in a file
changed since origin/main (committed, staged or not, untracked), those new or
changed in its list, and the Eudoxia-sited ones when Cargo.lock's Eudoxia
source differs from origin/main's. A site or base it cannot resolve runs. It
prints each plant it runs and why, or "0 plants touched". `--all` runs all of
them, at a release; `--list` prints the selection and runs none. The
README's example is a doctest (`src/lib.rs`, `Readme`), so `cargo test` fails
when it no longer compiles or no longer answers yes.
