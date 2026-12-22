// SPDX-License-Identifier: AGPL-3.0-or-later
//! A group's record read into what it decided, as Eudoxia's fold read it before the door read plain facts: [`fold`]
//! reads a carrier's record once into a [`GroupState`] (and what to remember next, [`Learned`]), [`facts_of`] turns a
//! state into the facts Eudoxia judges a use on, and [`check`], [`check_lend`], [`layers`], [`walk`] and [`room`]
//! answer over a state as a page or the House rules wasm calls them ([`group_json`]). Everything a use is judged by is
//! Eudoxia's, re-exported here; what a record says was decided is read here, with canon.
//!
//! Moved from Eudoxia's community crate (src/group.rs, group/fold.rs, group/record.rs, group/replay.rs, and the
//! state-reading halves of group/check.rs, group/door.rs, group/walk.rs and group/facts.rs) with its behaviour kept.
use alloc::{
    boxed::Box,
    collections::BTreeMap,
    string::{String, ToString},
    vec::Vec,
};
use eudoxia_community::group::facts::{Alternative, Decided, Handing};
pub use eudoxia_community::group::*;
use serde::{Deserialize, Serialize};

mod fold;
mod record;
pub mod replay;
pub(crate) use fold::evidence;
pub use fold::{Caution, Folded, Learned, advance, fold, fold_kept, fold_slice, handed, read};
pub use record::*;

/// A group's record read at one moment: everything [`check`] and a page need, and nothing about any one request.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GroupState {
    /// The evidence it was read from, as one digest: equal digests, equal states (at the same moment).
    pub evidence: String,
    pub at: i64,
    /// The next moment the same evidence can read otherwise: an act dated ahead, a wait ending, a value's own end, the
    /// second after a term of a place or a room.
    pub recheck: Option<i64>,
    /// Each scope's procedure in force now (none: the group's main one).
    pub procedures: Vec<(Option<String>, Procedure)>,
    pub proposals: Vec<Proposal>,
    /// The settings as each reading of the record holds them: one, unless an older entry could name either of two
    /// acts; none when there are more readings than are judged.
    pub views: Vec<View>,
    /// What can't be known, and what it shuts: a thing, or (none) every thing.
    pub unknown: Vec<Unknown>,
    pub whose: Whose,
    /// Each House rules entry and correction as the fold took it, in the record's order: counted, set aside before
    /// canon and why, taken as words that bind nothing and why, or as the record reader read it. None from a slice.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub entries: Vec<EntryRead>,
}

/// Every setting a reading holds, in or out of force, and who it says holds each room inside the house.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct View {
    pub settings: Vec<Held>,
    /// Each grant and withdrawal of a room inside the house that canon admitted, in the order they took effect.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub rooms: Vec<RoomChange>,
}

/// A grant or withdrawal of a room inside the house that canon admitted: its act, the room, whom (a person by key),
/// and from when.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub struct RoomChange {
    pub act: String,
    pub room: String,
    pub holder: String,
    pub change: Change,
    pub from: i64,
    /// Where a grant says so, when its term ends: the holder holds the room until then.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub until: Option<i64>,
    /// For a grant turned down, who turned it down and why, as a proposal's refusal says it.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub refused: Option<Refusal>,
    /// For one still waiting, who could still stop it under its procedure.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub stops: Option<Stops>,
}

/// Who could stop something waiting under its procedure, both ways: the nos canon would refuse it on now, and the nos
/// after which it can no longer pass whatever the rest say. A procedure may refuse only on more nos than it takes to
/// leave something unable to pass, so the two can differ. Each none where no nos alone would.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Stops {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub refused: Option<Nos>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cannot_pass: Option<Nos>,
}

/// How many more nos, each with a reason, and whose no can be one of them: those who decide it, by first key.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Nos {
    pub nos: u32,
    pub from: Vec<String>,
}

/// Whether a room is given, taken back, no longer held because its holder left the house, or a grant turned down.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Change {
    Given,
    TakenBack,
    /// Its holder left the house: canon ends their rooms with their place in it.
    Left,
    /// The grant was turned down: it never held.
    TurnedDown,
    /// Put to the room that decides it, still waiting: not yet given or taken back.
    Asked,
}

/// One proposal as the record holds it now: a setting, a removal of one, a rule in prose, or a change of how the group
/// decides ([`Adopts`]). Each is decided by canon, waits on whom it names, and carries every answer canon counts.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Proposal {
    pub act: String,
    pub by: Option<String>,
    /// Whose computer wrote it, by first key, where it was written there for `by`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub via: Option<String>,
    /// Its words as written (a setting's carry its value); none for a removal.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub text: Option<String>,
    /// For a change of how the group decides: what it would adopt.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub adopts: Option<Adopts>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub setting: Option<Setting>,
    /// The setting a removal takes away.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub removes: Option<String>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub replaces: Vec<String>,
    pub state: State,
    pub filed: i64,
    pub since: Option<i64>,
    pub deadline: Option<i64>,
    pub electorate: Vec<String>,
    pub unanswered: Vec<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub needs: Option<Needs>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub refused: Option<Refusal>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub replaced_by: Option<String>,
    /// Each answer canon counts, in the order written: one taken back, or dated before it, is none.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub answers: Vec<Answer>,
    /// For a sanction once agreed under a ladder: the rung that ladder allowed it, so a page says what would carry.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub allows: Option<Allowed>,
}

/// What a ladder allowed a sanction, and why: the sanctions it counted (the member's on the rule, in force before the
/// breach, since their last repair in force then), oldest first, the ladder it was held to, and the rung reached.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Allowed {
    pub counted: Vec<String>,
    pub ladder: String,
    pub rung: Rung,
}

/// A change of how the group decides: the procedure, for the scope it names (none: the group's main one).
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Adopts {
    pub scope: Option<String>,
    pub procedure: Procedure,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "state", content = "why", rename_all = "snake_case")]
pub enum State {
    Proposed,
    Agreed,
    /// Agreed, but this build can't read its value: it shuts what it names.
    Unfollowable,
    NotInEffect(Why),
    /// The readings of the record give it different states.
    Unsure,
}

/// How a room decides what is put to it: canon's procedure as a closed description, people by first key.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "rule", rename_all = "snake_case")]
pub enum Procedure {
    /// One person who decides the room says yes, alone.
    Standing,
    /// Every one of these people says yes; one objecting turns it down.
    Joint { people: Vec<String> },
    /// This many yeses carry it; this many against turn it down.
    Threshold { approve: u32, block: u32 },
    /// More than half of those who decide the room when it is put.
    Majority,
    /// Every one of them.
    Unanimous,
    /// At least, or more than, this share of them.
    Share {
        numerator: u32,
        denominator: u32,
        more_than: bool,
    },
    /// It holds after this many days unless one of them objects with a reason.
    Consent { days: u32 },
    /// Carried twice under `each`, with `between` in the middle.
    Twice { each: Box<Procedure>, between: Gap },
}

/// What passes between the two votes of [`Procedure::Twice`].
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "gap", rename_all = "snake_case")]
pub enum Gap {
    Days {
        days: u32,
    },
    /// Someone who didn't decide the room at the first vote has come to.
    Turnover,
}

/// How many more yeses carry something waiting, and whose yes can be one of them: given only where yeses alone can
/// carry it now (not a wait, nor a second vote's gap).
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Needs {
    pub yeses: u32,
    pub from: Vec<String>,
}

/// Why the group turned something down: one closed set.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Turned {
    /// One person's objection decided it.
    Objection,
    /// Enough of those who decide said no, or stopped deciding, that it can no longer carry.
    CantCarry,
    /// Nobody decided the room when it was put.
    NobodyDecides,
}

/// Who turned it down, by first key, when, and why: the objector, or those of its deciders who said no.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Refusal {
    pub why: Turned,
    pub by: Vec<String>,
    pub at: i64,
}

/// The JSON a surface sends: `{"fold": {record, at, learned, caution}}`, `{"layers": {state, offer}}`,
/// `{"check": {state, offer, use}}`, `{"check_lend": {state, lend, group, use}}` or `{"walk": {lend, states, sent}}`;
/// `{"ok": …}` back, or `{"error": …}` for anything not exactly one of them.
#[derive(Deserialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
enum Call {
    Fold {
        record: Record,
        at: i64,
        #[serde(default)]
        learned: Learned,
        #[serde(default)]
        caution: Caution,
    },
    Layers {
        state: GroupState,
        offer: Offer,
    },
    Check {
        state: GroupState,
        offer: Offer,
        #[serde(rename = "use")]
        use_: Use,
    },
    CheckLend {
        state: GroupState,
        lend: door::Lend,
        group: String,
        #[serde(rename = "use")]
        use_: Use,
    },
    Walk {
        lend: door::Lend,
        states: alloc::collections::BTreeMap<String, GroupState>,
        sent: door::Sent,
    },
}

/// [`fold`], [`layers`], [`check`], [`check_lend`] or [`walk`] over JSON.
pub fn group_json(input: &str) -> String {
    let said = |e: serde_json::Error| {
        let e = e.to_string();
        String::from(e.split(" at line ").next().unwrap_or_default())
    };
    let out = serde_json::from_str::<Call>(input)
        .map_err(said)
        .map(|c| match c {
            Call::Fold {
                record,
                at,
                learned,
                caution,
            } => {
                let (state, learned) = fold(&record, at, &learned, caution);
                serde_json::json!({ "state": state, "learned": learned })
            }
            Call::Layers { state, offer } => serde_json::json!(layers(&state, &offer)),
            Call::Check { state, offer, use_ } => serde_json::json!(check(&state, &offer, &use_)),
            Call::CheckLend {
                state,
                lend,
                group,
                use_,
            } => serde_json::json!(check_lend(&state, &lend, &group, &use_)),
            Call::Walk { lend, states, sent } => serde_json::json!(walk(&lend, &states, &sent)),
        });
    match out {
        Ok(v) => serde_json::json!({ "ok": v }),
        Err(e) => serde_json::json!({ "error": e }),
    }
    .to_string()
}

/// The facts a fold's `state` holds: the fold's reading of a record, turned into what Eudoxia judges a use on.
/// The facts a fold's `state` holds: this crate's own reading of a record, kept beside the institution's reader
/// until that reader hands over these facts itself.
pub fn facts_of(state: &GroupState) -> Facts {
    use canon_core::Scope;
    let settings = || (state.proposals.iter()).filter_map(|p| Some((p, p.setting.as_ref()?)));
    let decided: BTreeMap<String, Decided> = settings()
        .map(|(p, s)| {
            // Each person's latest answer, the later of two at one moment: a yes stands until they say otherwise.
            let mut latest: BTreeMap<&str, (i64, bool)> = BTreeMap::new();
            for a in p.answers.iter() {
                let Some(by) = a.by.as_deref() else { continue };
                if latest.get(by).is_none_or(|(at, _)| a.at >= *at) {
                    latest.insert(by, (a.at, a.agrees));
                }
            }
            let answered = latest.into_iter().filter(|(_, (_, yes))| *yes);
            let yes = (p.by.iter().cloned()).chain(answered.map(|(by, _)| by.into()));
            let d = Decided {
                room: s.scope.clone(),
                since: p.since,
                yes: yes.collect(),
            };
            (p.act.clone(), d)
        })
        .collect();
    let placed = |act: &str| (decided.get(act)?.room.as_deref()).and_then(Scope::new);
    let mut handings = Vec::new();
    for (p, s) in settings() {
        let (Value::Delegates(d), Some(from)) = (&s.value, p.since) else {
            continue;
        };
        let Some(room) = Scope::new(d.room.as_str()) else {
            continue;
        };
        // Only the group, from above the room, hands it a question, as canon's `Scope::over` says the higher of two
        // nested rooms decides: never the room itself, or one inside it.
        let above = |p: &Scope| p.over(Some(&room), false) == Ok(canon_core::Decides::Placed);
        if !placed(&p.act).as_ref().is_none_or(above) {
            continue;
        }
        let until = (state.proposals.iter())
            .filter(|q| q.removes.as_ref() == Some(&p.act) || q.replaces.contains(&p.act))
            .filter_map(|q| q.since)
            .min();
        let reaches = (decided.keys())
            .filter(|a| placed(a).is_some_and(|x| room.covers(&x)))
            .cloned()
            .collect();
        handings.push(Handing {
            act: p.act.clone(),
            thing: d.thing.clone(),
            kinds: d.kinds.clone(),
            room: d.room.as_str().into(),
            from,
            until,
            reaches,
        });
    }
    Facts {
        evidence: state.evidence.clone(),
        at: state.at,
        recheck: state.recheck,
        alternatives: (state.views.iter())
            .map(|v| Alternative {
                settings: v.settings.clone(),
            })
            .collect(),
        decided,
        handings,
        unknown: state.unknown.clone(),
    }
}

/// [`check_facts`] on the facts `state` holds.
pub fn check(state: &GroupState, offer: &Offer, use_: &Use) -> Decision {
    check_facts(&facts_of(state), offer, use_)
}

/// [`check_lend_facts`] on the facts `state` holds.
pub fn check_lend(state: &GroupState, lend: &door::Lend, group: &str, use_: &Use) -> Decision {
    check_lend_facts(&facts_of(state), lend, group, use_)
}

/// [`layers_facts`] on the facts `state` holds.
pub fn layers(state: &GroupState, offer: &Offer) -> Layers {
    layers_facts(&facts_of(state), offer)
}

/// [`walk_facts`] on the facts each group's state holds.
pub fn walk(lend: &door::Lend, states: &BTreeMap<String, GroupState>, sent: &door::Sent) -> Walk {
    walk_facts(lend, &facts_each(states), sent)
}

fn facts_each(states: &BTreeMap<String, GroupState>) -> BTreeMap<String, Facts> {
    (states.iter())
        .map(|(g, s)| (g.clone(), facts_of(s)))
        .collect()
}

/// The door over states: Eudoxia's door, its walk and its answer, each on the facts every state holds.
pub mod door {
    use super::{GroupState, facts_each, facts_of};
    use alloc::{collections::BTreeMap, string::String};
    pub use eudoxia_community::group::door::*;

    /// [`door_facts`] on the facts each group's state holds.
    pub fn door(
        lend: &Lend,
        states: &BTreeMap<String, GroupState>,
        sent: &Sent,
        at: i64,
    ) -> Result<Door, Unbuilt> {
        door_facts(lend, &facts_each(states), sent, at)
    }

    /// [`walk_facts`] on the facts each group's state holds.
    pub fn walk(lend: &Lend, states: &BTreeMap<String, GroupState>, sent: &Sent) -> Walk {
        walk_facts(lend, &facts_each(states), sent)
    }

    /// [`answer_facts`] on the facts `state` holds.
    pub fn answer(state: &GroupState, lend: &Lend, sent: &Sent, group: &str) -> Answer {
        answer_facts(&facts_of(state), lend, sent, group)
    }
}

/// One command approval in the group's room, as the record holds it now.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Placed {
    pub act: String,
    pub command: Command,
    pub status: Status,
}

/// Where an approval in the room stands: one closed set.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    Approved,
    Waiting,
    /// Agreed once and withdrawn or replaced since, or turned down.
    Ended,
    /// The record's readings hold it differently.
    Unsure,
}

/// Each command approval placed in the group's room, by its lender: none if the room has no procedure of its own;
/// why not, where something the approvals may rest on can't be known.
pub fn room(state: &GroupState) -> Result<Option<Vec<Placed>>, Reason> {
    let shut = (state.unknown.iter())
        .filter(|u| u.commands || u.thing.is_none())
        .map(|u| u.reason)
        .min();
    if let Some(reason) = shut {
        return Err(reason);
    }
    let room = Some(COMMANDS);
    if !(state.procedures.iter()).any(|(s, _)| s.as_deref() == room) {
        return Ok(None);
    }
    let placed = state.proposals.iter().filter_map(|p| {
        let Value::Command(command) = &p.setting.as_ref()?.value else {
            return None;
        };
        let status = match p.state {
            State::Agreed => Status::Approved,
            State::Proposed => Status::Waiting,
            State::Unsure => Status::Unsure,
            State::NotInEffect(Why::Withdrawn | Why::Superseded | Why::Refused | Why::Lapsed) => {
                Status::Ended
            }
            // Never put before the room, or the same submission again: no approval of the room's.
            State::NotInEffect(
                Why::NoProcedure
                | Why::AlreadyProposed
                | Why::OutsideHouse
                | Why::NotHolder
                | Why::Harsher
                | Why::NoLadder
                | Why::NotMember
                | Why::BreachLater,
            )
            | State::Unfollowable => {
                return None;
            }
        };
        let (act, command) = (p.act.clone(), command.clone());
        Some(Placed {
            act,
            command,
            status,
        })
    });
    Ok(Some(placed.collect()))
}
