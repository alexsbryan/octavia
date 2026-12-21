//! # octavia
//!
//! A thin bridge strung between two independent crates:
//!
//! - **canon** decides what a group decided: who holds what, under which
//!   procedure, from which source, since when.
//! - **Eudoxia** decides what those decisions let happen at a door: one use,
//!   judged from plain facts and an authenticated request. It depends on no
//!   canon crate.
//! - **octavia** reads canon's decisions and hands Eudoxia plain decided
//!   facts, each carrying the evidence it came from. It also serves a page's
//!   governance view: how a decision came about, citing the same decision as
//!   the use it explains.
//!
//! ## octavia creates no authority
//!
//! It never counts a vote, never invents a holder a record does not name,
//! and never issues a permit. It translates what canon decided and passes on
//! what Eudoxia needs; when canon has no answer, octavia says so rather than
//! supplying one. A governance view is an explanation, and grants nothing.
use canon_core::{Act, ActId, ActKind, Decides, Pull, Scope};
use canon_institution::group::{self, Absence, Declaration, Edition, Kind, Outcome};
use eudoxia_community::group::{
    Answer, COMMANDS, Setting, Value, Why,
    facts::Facts,
    filings::{self, Accepts, Away, Filing, Filings, Institution, Prior, Stands},
};
use std::collections::{BTreeMap, BTreeSet};

/// The room every member holds: the group itself.
const HOUSE: &str = "house";
/// The edition Eudoxia's door reads: answers count from the filing second, and a term's or a wait's end is a recheck.
const EDITION: Edition = Edition::WithTerms;
/// Most readings an unsure record is judged under: past it none is read, and every question waits as unsure.
const READINGS: usize = 64;
/// A member's acceptance of a seat, as the app writes it.
const ACCEPTS: &str = "svrngs.accepts/1";

/// A group's record as its carrier holds it: who belongs, every act, whether the chains were whole, and each entry it
/// couldn't tell the act of, as the acts it could be.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Record {
    pub members: Vec<Act>,
    pub acts: Vec<Act>,
    pub complete: bool,
    pub unsure: Vec<Vec<Act>>,
}

/// The facts Eudoxia judges a use on, from `record` at `at`: canon's reading of each alternative, as plain filings.
pub fn facts(record: &Record, at: i64) -> Facts {
    let view = Governance::of(record, at);
    let readings: Vec<Filings> = (view.each.iter().zip(view.readings()))
        .map(|(all, read)| Filings {
            filings: read.filings.iter().map(filing).collect(),
            accepts: accepts(all),
            next: read.next,
            unread: read.unread || !sound(all),
        })
        .collect();
    let institution = Canon {
        acts: view.each.into_iter().flatten().collect(),
    };
    let whole = record.complete || record.acts.is_empty();
    filings::facts(&readings, at, evidence(record), whole, &institution)
}

/// What a group decided and how, at one moment, each way its record can be read: what a page explains (who was asked,
/// who answered, what is waiting and until when, what would carry or stop it, what was refused and by whom) in canon's
/// own terms. It grants nothing; [`facts`] reads the same alternatives for a use.
pub struct Governance {
    members: Vec<Act>,
    each: Vec<Vec<Act>>,
    at: i64,
}

impl Governance {
    /// `record`'s alternatives at `at`, each with only the acts whose signatures canon counts.
    pub fn of(record: &Record, at: i64) -> Self {
        let each = (alternatives(record).iter())
            .map(|acts| counted(&record.members, acts))
            .collect();
        Governance {
            members: record.members.clone(),
            each,
            at,
        }
    }
    /// canon's reading of each alternative: one, unless the record leaves more open; none past what is judged.
    pub fn readings(&self) -> Vec<group::Reading<'_>> {
        let root = Scope::new(HOUSE).expect("the house is a room");
        (self.each.iter())
            .map(|all| group::read(EDITION, &root, &self.members, all, self.at, declared))
            .collect()
    }
}

/// Each alternative `record` leaves open, as the acts it holds; none past [`READINGS`].
fn alternatives(record: &Record) -> Vec<Vec<Act>> {
    let mut out = Some(vec![record.acts.clone()]);
    for each in &record.unsure {
        out = out
            .filter(|r| r.len().saturating_mul(each.len()) <= READINGS && !each.is_empty())
            .map(|r| {
                (r.iter())
                    .flat_map(|r| {
                        each.iter()
                            .map(move |a| [r.as_slice(), std::slice::from_ref(a)].concat())
                    })
                    .collect()
            });
    }
    out.unwrap_or_default()
}

/// The members and acts of an alternative whose signatures canon counts.
fn counted(members: &[Act], acts: &[Act]) -> Vec<Act> {
    let all: Vec<Act> = members.iter().chain(acts).cloned().collect();
    let unverified: BTreeSet<ActId> = (canon_core::sign::verify(&all).unverified.into_iter())
        .map(|(id, _)| id)
        .collect();
    all.into_iter()
        .filter(|a| !unverified.contains(&a.id))
        .collect()
}

/// Whether `acts` are each well formed and one content per id, canon's source check: if not, the record is unread.
fn sound(acts: &[Act]) -> bool {
    let mut seen = BTreeMap::new();
    acts.iter().all(|a| {
        let v = a.v <= canon_core::FORMAT_VERSION
            && a.v >= a.kind.min_version()
            && !((a.sig.is_some() || !a.refs.is_empty()) && a.v < canon_core::SIGNED_VERSION)
            && Act::new(a.kind.clone(), a.ts_unix, a.actor.clone()).id == a.id;
        let d = (canon_core::sign::digest(a), a.sig.clone());
        v && seen
            .insert(a.id.clone(), d.clone())
            .is_none_or(|old| old == d)
    })
}

/// What a setting's words declare to canon: the room they name, and the facts that change how canon files them. The
/// words are Eudoxia's to read; what they make of a filing is canon's.
fn declared(text: &str) -> Option<Declaration> {
    let person = |key: &str| format!("human:{key}");
    let (scope, kind) = match Setting::read(text)? {
        Ok(s) => {
            let kind = match &s.value {
                Value::Seat(seat) => Kind::Track {
                    member: person(&seat.member),
                },
                Value::Sanction(x) => Kind::Requires {
                    member: person(&x.person),
                    earliest: x.breach,
                },
                Value::Command(c) => Kind::Placed {
                    issuer: person(&c.lender),
                    required: COMMANDS.into(),
                },
                _ => Kind::Ordinary,
            };
            (s.scope, kind)
        }
        Err(u) => (u.scope, Kind::Ordinary),
    };
    let scope = scope.and_then(|s| Scope::new(&s));
    Some(Declaration { scope, kind })
}

/// A person's first key from canon's actor; none for the house itself or anyone not a person.
fn key(actor: &str) -> Option<String> {
    actor.strip_prefix("human:").map(String::from)
}

/// One of canon's filings, as Eudoxia reads one: its words, what it removes or replaces, and how canon decided it.
fn filing(f: &group::Filed) -> Filing {
    let (words, replaces) = match (&f.act.kind, &f.removes) {
        (_, Some(_)) => (None, Vec::new()),
        (ActKind::Assert { text, .. }, None) => (Some(text.clone()), Vec::new()),
        (ActKind::Supersede { text, old, .. }, None) => (
            Some(text.clone()),
            old.iter().map(ToString::to_string).collect(),
        ),
        _ => (None, Vec::new()),
    };
    let stands = match &f.decision.outcome {
        Outcome::Outside => Stands::Words(Why::OutsideHouse),
        Outcome::NotHolder => Stands::Words(Why::NotHolder),
        Outcome::NotMember => Stands::Words(Why::NotMember),
        Outcome::TooEarly => Stands::Words(Why::BreachLater),
        Outcome::NoProcedure => Stands::Words(Why::NoProcedure),
        Outcome::Repeated => Stands::Words(Why::AlreadyProposed),
        Outcome::Withdrawn => Stands::Words(Why::Withdrawn),
        Outcome::Superseded => Stands::Words(Why::Superseded),
        Outcome::Agreed(Some(t)) => Stands::Agreed(*t),
        // Agreed at a moment canon doesn't name: not in force here, never given one.
        Outcome::Agreed(None) | Outcome::Waiting(_) => Stands::Waiting,
        Outcome::Refused(_) => Stands::Refused,
    };
    let answers = (f.decision.answers.iter())
        .map(|s| Answer {
            act: s.act.to_string(),
            by: key(&s.by),
            via: None,
            agrees: s.position.pull == Pull::Toward,
            because: s.position.because.clone(),
            at: s.at,
        })
        .collect();
    Filing {
        act: f.act.id.to_string(),
        by: key(&f.act.actor),
        words,
        filed: f.filed,
        removes: f.removes.clone(),
        replaces,
        stands,
        answers,
        away: f.absence.map(|a| match a {
            Absence::AtFiling => Away::AtFiling,
            Absence::SinceAgreement => Away::SinceAgreement,
        }),
    }
}

/// Each acceptance of a seat in `all`: a member's own note naming the seat's act, and nothing else.
fn accepts(all: &[Act]) -> Vec<Accepts> {
    (all.iter())
        .filter_map(|a| {
            let ActKind::Annotation { kind, body } = &a.kind else {
                return None;
            };
            let seat = body.get("appointment")?.as_str()?;
            (kind == ACCEPTS && body.len() == 1).then_some(Accepts {
                act: a.id.to_string(),
                by: key(&a.actor)?,
                seat: seat.into(),
                at: a.ts_unix,
            })
        })
        .collect()
}

/// The record's evidence, as a set: every act's id, canon digest and signature, and whether the chains were whole.
fn evidence(record: &Record) -> String {
    let acts = record.members.iter().chain(&record.acts);
    let set: BTreeSet<_> = acts
        .map(|a| (a.id.to_string(), canon_core::sign::digest(a), a.sig.clone()))
        .collect();
    let digests = |acts: &Vec<Act>| -> BTreeSet<String> {
        acts.iter().map(canon_core::sign::digest).collect()
    };
    let unsure: BTreeSet<_> = record.unsure.iter().map(digests).collect();
    let bytes = serde_json::to_vec(&(set, record.complete, unsure)).expect("strings serialize");
    canon_core::id::digest_hex(&bytes)
}

/// canon, asked what only it says: which room is inside which, and what a ladder counts.
struct Canon {
    acts: Vec<Act>,
}

/// A decision a ladder may count, as canon's ladder reads one.
struct Counts {
    citing: Vec<ActId>,
    outcome: canon_core::Outcome,
}

impl canon_core::Counted for Counts {
    fn about(&self) -> &str {
        ""
    }
    fn citing(&self) -> &[ActId] {
        &self.citing
    }
    fn outcome(&self) -> canon_core::Outcome {
        self.outcome
    }
}

impl Canon {
    /// `cites` and every rule it replaced, as the record's replacements name them.
    fn lineage(&self, cites: &str) -> Vec<ActId> {
        let mut ids = vec![ActId::from_raw(cites)];
        let mut i = 0;
        while let Some(id) = ids.get(i).cloned() {
            for a in self.acts.iter().filter(|a| a.id == id) {
                if let ActKind::Supersede { old, .. } = &a.kind {
                    let new: Vec<_> = old.iter().filter(|o| !ids.contains(o)).cloned().collect();
                    ids.extend(new);
                }
            }
            i += 1;
        }
        ids
    }
}

impl Institution for Canon {
    fn within(&self, inner: Option<&str>, outer: Option<&str>) -> bool {
        match (inner.map(Scope::new), outer.map(Scope::new)) {
            (_, None) => true,
            (Some(Some(i)), Some(Some(o))) => o.covers(&i),
            _ => false,
        }
    }
    fn above(&self, placed: Option<&str>, room: &str) -> bool {
        let Some(room) = Scope::new(room) else {
            return false;
        };
        match placed.map(Scope::new) {
            None => true,
            Some(Some(p)) => p.over(Some(&room), false) == Ok(Decides::Placed),
            Some(None) => false,
        }
    }
    fn counted(&self, prior: &[Prior], cites: &str) -> Vec<String> {
        let counts: Vec<Counts> = (prior.iter())
            .map(|p| Counts {
                citing: vec![ActId::from_raw(&p.cites)],
                outcome: match p.sanction {
                    true => canon_core::Outcome::Conflicts,
                    false => canon_core::Outcome::Supported,
                },
            })
            .collect();
        let lineage = self.lineage(cites);
        let counted = canon_core::ladder(counts.iter(), canon_core::Keyed::Cited(&lineage), true);
        let index = |c: &&Counts| counts.iter().position(|x| std::ptr::eq(x, *c));
        (counted.iter().filter_map(index))
            .map(|i| prior[i].act.clone())
            .collect()
    }
}
