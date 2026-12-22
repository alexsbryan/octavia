//! A page's governance view is canon's own reading, and it cites the same decision the facts a use is judged on hold.
use canon_core::{Act, ActKind};
use canon_institution::group::Outcome;
use octavia::group::{Limit, Setting, Standing, ThingId, Value};
use octavia::{Governance, group::Slice as Record};
use serde_json::{Value as Json, json};

fn act(v: Json, at: i64, by: &str) -> Act {
    let kind = serde_json::from_value::<ActKind>(v).unwrap();
    Act::new(kind, at, format!("human:{by}-key"))
}

/// Kim and Bo, deciding by most of them from 1000; Kim puts that only Kim may use the printer at 1100.
fn record(answers: Vec<Act>) -> (Record, String) {
    let g = "house:g1";
    let grant = |who: String| {
        let v = json!({"op":"grant","holder":who,"scope":"house"});
        Act::new(serde_json::from_value(v).unwrap(), 1, g)
    };
    let mut members = vec![grant(g.into())];
    members.extend(["kim", "bo"].map(|p| grant(format!("human:{p}-key"))));
    let most = json!({"op":"ratification","text":"Most of you agree.","rule":{"rule":"majority"}});
    let only = Value::Limit(Limit {
        thing: Some(ThingId("printer".into())),
        members: Some(["kim-key".to_string()].into()),
        ..Limit::default()
    });
    let text = Setting {
        scope: None,
        value: only,
    }
    .text();
    let only = act(json!({"op":"assert","text":text}), 1100, "kim");
    let id = only.id.to_string();
    let mut acts = vec![act(most, 1000, "kim"), only];
    acts.extend(answers);
    let record = Record {
        members,
        acts,
        complete: true,
        unsure: vec![],
        withheld: vec![],
        holds: false,
    };
    (record, id)
}

/// Waiting on Bo: the view says who is still to answer; the facts hold the same act out of force.
#[test]
fn a_waiting_proposal_is_explained_and_binds_nothing() {
    let (r, id) = record(vec![]);
    let view = Governance::of(&r, 2000);
    let readings = view.readings();
    let filed = (readings[0].filings.iter())
        .find(|f| f.act.id.as_str() == id)
        .unwrap();
    let Outcome::Waiting(pending) = &filed.decision.outcome else {
        panic!("{:?}", filed.decision.outcome)
    };
    assert_eq!(pending.unanswered, vec!["human:bo-key".to_string()]);
    let f = octavia::facts(&r, 2000);
    let held = (f.alternatives[0].settings.iter())
        .find(|h| h.act == id)
        .unwrap();
    assert_eq!(held.standing, Standing::Out);
    assert_eq!(f.decided[&id].since, None);
}

/// Bo objects: the view says it was refused and by whom; the facts hold it out of force, never in.
#[test]
fn a_refusal_is_explained_by_who_refused() {
    let (_, id) = record(vec![]);
    let no = json!({"op":"position","about":id,"pull":"against","because":"I object."});
    let (r, _) = record(vec![act(no, 1200, "bo")]);
    let view = Governance::of(&r, 2000);
    let readings = view.readings();
    let filed = (readings[0].filings.iter())
        .find(|f| f.act.id.as_str() == id)
        .unwrap();
    let Outcome::Refused(refusal) = &filed.decision.outcome else {
        panic!("{:?}", filed.decision.outcome)
    };
    assert!(
        refusal.by.iter().any(|b| b.contains("bo-key")),
        "{refusal:?}"
    );
    let f = octavia::facts(&r, 2000);
    let held = (f.alternatives[0].settings.iter())
        .find(|h| h.act == id)
        .unwrap();
    assert_eq!(held.standing, Standing::Out);
}
