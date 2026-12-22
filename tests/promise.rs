//! One warranted answer across the readings a record leaves open: a request bound to an appointment is let in only
//! where one appointment works in every reading, and two readings never pool into one seat.
mod house;
use canon_core::{Act, ActKind};
use eudoxia as k;
use octavia::group::Slice as Record;
use octavia::group::{
    Active, Amount, Asked, Decision, Declared, Job, Offer, Seat, Setting, Starts, Takes, ThingId,
    Use, Value, Who, check_lend_facts,
    door::{self, Comes, Gives, Lend, Sent, Stated, Using},
    facts::Facts,
};
use serde_json::{Value as Json, json};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};

const SET: &str = "set_temperature";
const AT: i64 = 2000;

fn key(who: &str) -> String {
    format!("{who}-key")
}

fn act(v: Json, at: i64, by: &str) -> Act {
    let kind = serde_json::from_value::<ActKind>(v).unwrap();
    Act::new(kind, at, format!("human:{}", key(by)))
}

fn printer() -> ThingId {
    ThingId("printer".into())
}

fn setting(value: Value, at: i64, by: &str) -> Act {
    let text = Setting { scope: None, value }.text();
    act(json!({"op":"assert","text":text}), at, by)
}

fn prose(text: &str, at: i64) -> Act {
    act(json!({"op":"assert","text":text}), at, "kim")
}

/// Kim's house, deciding by most of its one member from 1000, with an operators job on the printer agreed at 1100,
/// taken up as `takes` says.
fn house(takes: Takes) -> (Vec<Act>, Vec<Act>, String) {
    let g = "house:g1";
    let grant = |who: String, at| {
        let v = json!({"op":"grant","holder":who,"scope":"house"});
        Act::new(serde_json::from_value(v).unwrap(), at, g)
    };
    let members = vec![
        grant(g.into(), 0),
        grant(format!("human:{}", key("kim")), 1),
    ];
    let most = json!({"op":"ratification","text":"Most of you agree.","rule":{"rule":"majority"}});
    let job = setting(
        Value::Job(Job {
            thing: Some(printer()),
            name: "operators".into(),
            may: [SET.to_string()].into(),
            starts: Starts::OnDecision,
            takes,
        }),
        1100,
        "kim",
    );
    let id = job.id.to_string();
    (members, vec![act(most, 1000, "kim"), job], id)
}

fn seat(job: &str, at: i64) -> Act {
    let seat = Seat {
        job: job.into(),
        member: key("kim"),
    };
    setting(Value::Seat(seat), at, "kim")
}

/// Sam's printer, set up to 260 °C, needing the house's approval.
fn lend() -> Lend {
    let ops = BTreeMap::from([(
        SET.to_string(),
        Declared::Amount {
            unit: "celsius".into(),
            most: Some(260),
        },
    )]);
    Lend {
        lender: key("sam"),
        resource: printer().0,
        offer: Offer {
            thing: printer(),
            at_once: None,
            guests: false,
            ops,
        },
        requires: ["g1".to_string()].into(),
        narrows: BTreeSet::new(),
        gives: [(
            "g1".to_string(),
            Gives {
                kinds: [door::Kind::Job].into(),
                acts: BTreeSet::new(),
            },
        )]
        .into(),
    }
}

fn principal(who: &str) -> k::Principal {
    let seed: [u8; 32] = Sha256::digest(who.as_bytes()).into();
    let key = ed25519_dalek::SigningKey::from_bytes(&seed).verifying_key();
    k::Principal::new(key.to_bytes()).unwrap()
}

/// Kim setting 240 °C as a member, under the jobs `jobs`.
fn sent(jobs: Vec<Active>) -> Sent {
    Sent {
        person: key("kim"),
        principal: principal("kim"),
        comes: Comes::Member,
        verb: SET.into(),
        amount: Some(Stated {
            name: "temperature".into(),
            unit: "celsius".into(),
            value: 240,
        }),
        using: Using {
            everyone: Some(1),
            ours: [("g1".to_string(), 1)].into(),
        },
        jobs,
    }
}

fn asked(jobs: Vec<Active>) -> Use {
    Use {
        who: Who::Member(key("kim")),
        thing: printer(),
        jobs,
        op: Some(Asked {
            op: SET.into(),
            amount: Some(Amount {
                value: 240,
                unit: "celsius".into(),
            }),
            key: Some("temperature".into()),
        }),
    }
}

/// What the kernel and a page say of Kim's request on `f`.
fn verdict(f: &Facts, jobs: Vec<Active>) -> (k::Decision, Decision) {
    let groups = BTreeMap::from([("g1".to_string(), f.clone())]);
    let d = door::door_facts(&lend(), &groups, &sent(jobs.clone()), f.at).unwrap();
    let door = k::inspect(&d.basis, &d.effect, &k::Evidence::default()).decision;
    (door, check_lend_facts(f, &lend(), "g1", &asked(jobs)))
}

/// The house's record, its job taken up as `takes`, with one entry that could be either of `either`.
fn read_as(takes: Takes, acts: Vec<Act>, either: Vec<Act>) -> Facts {
    let (members, mut all, _) = house(takes);
    all.extend(acts);
    let record = Record {
        members,
        acts: all,
        complete: true,
        unsure: vec![either],
        withheld: vec![],
        holds: false,
    };
    octavia::facts(&record, AT)
}

fn read(acts: Vec<Act>, either: Vec<Act>) -> Facts {
    read_as(Takes::Held, acts, either)
}

fn permitted(v: &(k::Decision, Decision)) -> bool {
    v.0 == k::Decision::Permitted && matches!(v.1, Decision::Permit { .. })
}

/// Seat 6 in both readings: one appointment works in every world, so she is let in.
#[test]
fn the_same_seat_in_both_readings_lets_her_in() {
    let (.., job) = house(Takes::Held);
    let six = seat(&job, 1200);
    let f = read(vec![six], vec![prose("one", 1300), prose("two", 1300)]);
    assert_eq!(f.alternatives.len(), 2);
    assert!(permitted(&verdict(&f, vec![])), "{f:?}");
}

/// Seat 6 in one reading and seat 9 in the other: each alone lets her in, but on different appointments, so neither
/// the door nor the page does.
#[test]
fn seat_six_or_seat_nine_never_pool_into_one_seat() {
    let (.., job) = house(Takes::Held);
    let (six, nine) = (seat(&job, 1200), seat(&job, 1300));
    for one in [&six, &nine] {
        let f = read(vec![], vec![one.clone()]);
        assert!(permitted(&verdict(&f, vec![])));
    }
    let f = read(vec![], vec![six, nine]);
    let v = verdict(&f, vec![]);
    assert_eq!(v.0, k::Decision::Undetermined, "{v:?}");
    assert!(matches!(v.1, Decision::Unknown { .. }), "{v:?}");
}

/// Seat 6 in one reading and none in the other: unknown, never a yes.
#[test]
fn a_seat_or_a_vacancy_is_unknown() {
    let (.., job) = house(Takes::Held);
    let f = read(vec![], vec![seat(&job, 1200), prose("none", 1200)]);
    let v = verdict(&f, vec![]);
    assert_eq!(v.0, k::Decision::Undetermined, "{v:?}");
    assert!(matches!(v.1, Decision::Unknown { .. }), "{v:?}");
}

/// No seat in either reading: a refusal both ways.
#[test]
fn a_vacancy_in_both_readings_is_refused() {
    let f = read(vec![], vec![prose("one", 1200), prose("two", 1200)]);
    let v = verdict(&f, vec![]);
    assert_eq!(v.0, k::Decision::Refused, "{v:?}");
    assert!(matches!(v.1, Decision::Refused { .. }), "{v:?}");
}

/// A request pinned to seat 9 binds to seat 9 alone: seat 6 held in every reading never stands in for it. Where the
/// readings differ between 6 and 9, a pin to 6 finds it missing in one, so no yes.
#[test]
fn a_request_pinned_to_a_seat_binds_to_that_seat_alone() {
    let (.., job) = house(Takes::Named);
    let (six, nine) = (seat(&job, 1200), seat(&job, 1300));
    let pinned = |s: &Act| {
        vec![Active {
            job: "operators".into(),
            seat: Some(s.id.to_string()),
            accepted: None,
        }]
    };
    let both = vec![prose("one", 1300), prose("two", 1300)];
    let f = read_as(Takes::Named, vec![six.clone()], both);
    let v = verdict(&f, pinned(&six));
    assert!(permitted(&v), "{v:?}");
    assert!(!permitted(&verdict(&f, pinned(&nine))));
    let f = read_as(Takes::Named, vec![], vec![six.clone(), nine]);
    assert!(!permitted(&verdict(&f, pinned(&six))));
}

/// Sam and Tess's house, whose commands room Tess alone decides, approving Kim's 240 °C twice: J at 1200 and, in the
/// same words, K at 1300, each put by Sam and agreed by Tess. Sam then asks to remove each; Tess's last entry says yes
/// to one of the removals, or `instead`, and which can't be told. The record read both ways.
fn two_approvals(
    instead: impl FnOnce(&mut house::House, &str, &str) -> (Act, Act),
) -> (Facts, String, String) {
    use octavia::group::{COMMANDS, Command, Key};
    let mut h = house::House::new(&["sam", "tess"]);
    let tess = json!({"rule":"joint","holders":[format!("human:{}", key("tess"))]});
    h.adopt(COMMANDS, tess, 1100, "sam");
    let command = Value::Command(Command {
        key: Some(Key {
            max: 240,
            min: 240,
            name: "temperature".into(),
            unit: "celsius".into(),
        }),
        lender: key("sam"),
        names: vec![],
        people: [key("kim")].into(),
        resource: printer().0,
        v: 1,
        verb: SET.into(),
    });
    let mut approve = |at| {
        let id = h.propose(Some(COMMANDS), command.clone(), at, "sam");
        h.place(&id, COMMANDS, at, "sam");
        h.yes(&id, at + 1, "tess");
        id
    };
    let (j, k) = (approve(1200), approve(1300));
    let (no_j, no_k) = (h.retract(&j, 1400, "sam"), h.retract(&k, 1401, "sam"));
    let either = instead(&mut h, &no_j, &no_k);
    let record = Record {
        members: h.members(),
        acts: h.acts.clone(),
        complete: true,
        unsure: vec![vec![either.0, either.1]],
        withheld: vec![],
        holds: false,
    };
    (octavia::facts(&record, AT), j, k)
}

fn yes_to(about: &str, at: i64) -> Act {
    act(
        json!({"op":"position","about":about,"pull":"toward","because":""}),
        at,
        "tess",
    )
}

/// What the door's walk said of the house, and the approvals a page's yes cites.
fn cited(f: &Facts) -> (door::Answer, Vec<String>) {
    let groups = BTreeMap::from([("g1".to_string(), f.clone())]);
    let d = door::door_facts(&lend(), &groups, &sent(vec![]), f.at).unwrap();
    let by = match check_lend_facts(f, &lend(), "g1", &asked(vec![])) {
        Decision::Permit { by, .. } => by,
        _ => vec![],
    };
    (d.walk.groups["g1"].clone(), by)
}

/// J stands in one reading and K in the other: each lets Kim in alone, but no one approval is in both, so there is no
/// warrant to cite and no yes, at the door or on the page.
#[test]
fn j_in_one_reading_and_k_in_the_other_warrant_nothing() {
    let (f, ..) = two_approvals(|_, no_j, no_k| (yes_to(no_j, 1500), yes_to(no_k, 1500)));
    assert_eq!(f.alternatives.len(), 2);
    let v = verdict(&f, vec![]);
    assert_eq!(v.0, k::Decision::Undetermined, "{v:?}");
    assert!(matches!(v.1, Decision::Unknown { .. }), "{v:?}");
}

/// J and K in one reading, K alone in the other: K is in both, so Kim is let in on K, and the door and the page cite K.
#[test]
fn k_in_every_reading_lets_kim_in_on_k() {
    let (f, _, k) = two_approvals(|_, no_j, _| (yes_to(no_j, 1500), prose("nothing", 1500)));
    assert_eq!(f.alternatives.len(), 2);
    assert!(permitted(&verdict(&f, vec![])));
    let (at_door, by) = cited(&f);
    assert!(
        matches!(&at_door, door::Answer::Yes { by, .. } if *by == vec![k.clone()]),
        "{at_door:?}"
    );
    assert_eq!(by, vec![k]);
}
