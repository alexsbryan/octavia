//! The access-model comparisons, once a probe beside the wasm build, as a test: 23 uses of a thing a group's jobs keep,
//! each with the answer the access model gives. Each setting is written as `Setting::text` writes it, so a change of
//! how a value is spelled can't leave these reading prose; the probe had drifted so (a job without `starts` read as
//! words, and every answer was unknown).
//! The expected answers are the probe's, its reason names read as the lean ones (`over_lender` is `over_owner`).
//!
//! Changed with the format, never the expectation: an office written without `grant` (joint) is two jobs and one
//! `together` of them; `grant: alone` is a job alone; a thing is named by its stable id. A decision written by name
//! has no lean counterpart (no name-wide scope): those two comparisons are said unrepresented, never passed.
mod house;
use house::House;
use octavia::group::{
    self, GroupState, Job, Offer, Seat, Starts, Takes, ThingId, Together, Use, Value,
};
use serde_json::{Value as Json, json};

const X: &str = "ana-key/films-1";
const Y: &str = "bo-key/catalogue-7";

/// A house whose settings carry by Ana's proposal and Bo's and Cy's yes.
struct Shelf {
    house: House,
}

impl Shelf {
    fn carry(&mut self, value: Value, at: i64) -> String {
        let id = self.house.propose(None, value, at, "ana");
        self.house.yes(&id, at + 10, "bo");
        self.house.yes(&id, at + 20, "cy");
        id
    }
    fn job(&mut self, name: &str, may: &str, at: i64) -> String {
        let job = Job {
            thing: Some(ThingId(X.into())),
            name: name.into(),
            may: [may.into()].into(),
            starts: Starts::OnDecision,
            takes: Takes::Named,
        };
        self.carry(Value::Job(job), at)
    }
    fn seat(&mut self, job: &str, member: &str, at: i64) {
        let seat = Seat {
            job: job.into(),
            member: member.into(),
        };
        self.carry(Value::Seat(seat), at);
    }
    fn together(&mut self, at: i64) {
        let together = Together {
            thing: Some(ThingId(X.into())),
            op: "feature".into(),
            jobs: ["curator".into(), "editor".into()].into(),
        };
        self.carry(Value::Together(together), at);
    }
    fn state(&self) -> GroupState {
        self.house.state(2100)
    }
}

/// Kim the curator of X, who may feature.
fn base() -> Shelf {
    let mut s = Shelf {
        house: House::new(&["ana", "bo", "cy", "kim", "dee"]),
    };
    let curator = s.job("curator", "feature", 1100);
    s.seat(&curator, "kim-key", 1300);
    s
}

/// An editor job beside the curator's; two jobs keeping `feature`, unless `alone`, grant it only together.
fn with_editor(op: &str, member: &str, alone: bool) -> Shelf {
    let mut s = base();
    let editor = s.job("editor", op, 1700);
    s.seat(&editor, member, 1900);
    if op == "feature" && !alone {
        s.together(1950);
    }
    s
}

struct Asked {
    jobs: Vec<&'static str>,
    op: Json,
    thing: &'static str,
    ops: Json,
}

fn asked(jobs: &[&'static str]) -> Asked {
    Asked {
        jobs: jobs.to_vec(),
        op: json!({"op": "feature", "amount": {"unit": "days", "value": 1}}),
        thing: X,
        ops: json!({}),
    }
}

/// The answer as the probe said it: `permitted`, or `<decision>/<reason>`.
fn answer(s: &Shelf, a: &Asked) -> (bool, String) {
    let mut ops = json!({"feature": {"amount": {"unit": "days", "most": 3}}});
    ops.as_object_mut()
        .unwrap()
        .extend(a.ops.as_object().unwrap().clone());
    let offer: Offer =
        serde_json::from_value(json!({"thing": a.thing, "at_once": 5, "guests": true, "ops": ops}))
            .unwrap();
    let jobs: Vec<Json> = a.jobs.iter().map(|j| json!({"job": j})).collect();
    let use_: Use = serde_json::from_value(
        json!({"who": {"member": "kim-key"}, "thing": a.thing, "jobs": jobs, "op": a.op}),
    )
    .unwrap();
    let d = serde_json::to_value(group::check(&s.state(), &offer, &use_)).unwrap();
    let permit = d["decision"] == "permit";
    let said = match permit {
        true => "permitted".into(),
        false => format!(
            "{}/{}",
            d["decision"].as_str().unwrap(),
            d["reason"].as_str().unwrap_or("")
        ),
    };
    (permit, said)
}

#[test]
fn every_access_model_comparison_answers_as_the_model_does() {
    let alone = base();
    let other = with_editor("list", "kim-key", false);
    let joint = with_editor("feature", "kim-key", false);
    let both = with_editor("feature", "kim-key", true);
    let mut together = with_editor("feature", "kim-key", true);
    together.together(2000);
    let over = Asked {
        op: json!({"op": "feature", "amount": {"unit": "days", "value": 4}}),
        ..asked(&["curator", "editor"])
    };
    let on = |thing| Asked {
        thing,
        ..asked(&["curator"])
    };
    let list = |jobs| Asked {
        op: json!({"op": "list"}),
        ops: json!({"list": "no_amount"}),
        ..asked(jobs)
    };
    let unstated = Asked {
        op: json!({"op": "feature"}),
        ..asked(&["curator"])
    };
    let elsewhere = with_editor("list", "ana-key", false);
    let comparisons: Vec<(&str, &Shelf, Asked, &str)> = vec![
        (
            "curator alone before adding editor",
            &alone,
            asked(&["curator"]),
            "permitted",
        ),
        (
            "unrelated editor grant",
            &other,
            asked(&["curator"]),
            "permitted",
        ),
        (
            "editor only grants list",
            &other,
            asked(&["editor"]),
            "blocked",
        ),
        (
            "joint, curator only",
            &joint,
            asked(&["curator"]),
            "blocked",
        ),
        ("joint, editor only", &joint, asked(&["editor"]), "blocked"),
        (
            "either role, curator active",
            &both,
            asked(&["curator"]),
            "permitted",
        ),
        (
            "either role, editor active",
            &both,
            asked(&["editor"]),
            "permitted",
        ),
        (
            "joint, both active",
            &joint,
            asked(&["curator", "editor"]),
            "permitted",
        ),
        (
            "together, editor only",
            &together,
            asked(&["editor"]),
            "blocked",
        ),
        (
            "together, both active",
            &together,
            asked(&["curator", "editor"]),
            "permitted",
        ),
        ("neither active", &both, asked(&[]), "blocked"),
        (
            "both still subject to owner",
            &both,
            over,
            "refused/over_owner",
        ),
        // Kim's edit is granted for X by its id, so a rename keeps it (the name is not in the use at all) and a thing
        // lent under the same name in its place does not.
        ("original X", &alone, on(X), "permitted"),
        ("unrelated Y", &alone, on(Y), "blocked"),
        ("X renamed", &alone, on(X), "permitted"),
        ("Y using the old name", &alone, on(Y), "blocked"),
        (
            "list with no arguments",
            &other,
            list(&["editor"]),
            "permitted",
        ),
        (
            "list under the wrong role",
            &other,
            list(&["curator"]),
            "refused/not_activated",
        ),
        (
            "feature missing required days",
            &alone,
            unstated,
            "refused/malformed",
        ),
        (
            "both assigned, only curator grants feature",
            &other,
            asked(&["curator", "editor"]),
            "permitted",
        ),
        (
            "editor assigned to another person",
            &elsewhere,
            asked(&["curator", "editor"]),
            "blocked",
        ),
    ];
    // Unrepresented, never passed: "by name: X" and "by name: Y using the old name" (no name-wide scope).
    let wrong: Vec<String> = (comparisons.iter())
        .filter_map(|(label, shelf, a, want)| {
            let (permit, said) = answer(shelf, a);
            let ok = match *want {
                "blocked" => !permit,
                "permitted" => permit,
                exact => said == exact,
            };
            (!ok).then(|| format!("{label}: expected {want}, got {said}"))
        })
        .collect();
    assert_eq!(comparisons.len() + 2, 23);
    assert!(wrong.is_empty(), "{wrong:#?}");
}
