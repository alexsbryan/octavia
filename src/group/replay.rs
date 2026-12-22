// SPDX-License-Identifier: AGPL-3.0-or-later
//! A door decision kept so that another computer recomputes it: the kernel's [`k::DecisionRecord`] beside what it
//! can't carry (the lend as declared, its offer's bytes with it, the command as sent with its counts, for each group
//! the digest of the exact record bytes the door folded, with the reader's memory and caution it folded them under, and
//! each group's answer, so why a group refused replays too).
//! [`replay`] needs only a [`Kept`] and the record bytes it pins, so a refusal and an undetermined answer replay as a
//! permit does, and a record appended to since gives no verdict at all, never another one. A decision is read [`By`]
//! the fold or by [`crate::facts`], and replays only as it was read.
use super::{
    Caution, Facts, Learned, Record,
    door::{self, Answer, Lend, Sent, Unbuilt, Walk},
    facts_of, fold,
};
use alloc::{collections::BTreeMap, string::String, vec::Vec};
use eudoxia as k;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

/// What the door read of one group's record: the SHA-256 of the exact bytes it folded (the head it read), and the
/// memory and caution it folded them under.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Read {
    pub sha256: String,
    pub learned: Learned,
    pub caution: Caution,
}

/// How a door decision read each group's record into facts: [`facts_of`] the [`fold`], or [`crate::facts`] over the
/// slice [`read`](super::read) gives. Both give the same facts but the evidence, which the kernel holds, so a decision
/// replays only by the one it was read by.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum By {
    Fold,
    Facts,
}

/// One door decision as kept: its inputs and the kernel's record of it. Evidence of a past judgment, never a permit.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Kept {
    /// How each group's record was read.
    pub by: By,
    pub lend: Lend,
    pub sent: Sent,
    pub at: i64,
    /// Each group whose record the door held, by id; a group on the lend's path not here was missing, as it is again.
    pub read: BTreeMap<String, Read>,
    /// Each group's answer on the lend's path, by id: what let it in, or what kept it out.
    pub answers: BTreeMap<String, Answer>,
    pub decision: k::DecisionRecord<k::Request>,
}

/// A door decision as made: kept, with the walk it was built from.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Decided {
    pub kept: Kept,
    pub walk: Walk,
}

/// Why a kept decision gives no verdict: bytes it pins not given or not the ones pinned, unreadable, a question the door
/// can't build, the kernel finding another context or judgment than the one kept, or a group answering otherwise.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Unreplayed {
    NotGiven(String),
    NotPinned(String),
    Unreadable(String),
    Unbuilt(Unbuilt),
    Kernel(k::ReplayError),
    Answered(String),
}

/// The hex SHA-256 of `bytes`: how a [`Read`] pins a record.
pub fn pin(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| alloc::format!("{b:02x}"))
        .collect()
}

/// Each group's facts from `bytes` as `read` pins them, read `by` the fold or by [`crate::facts`] at `at`.
fn facts(
    by: By,
    read: &BTreeMap<String, Read>,
    bytes: &BTreeMap<String, Vec<u8>>,
    at: i64,
) -> Result<BTreeMap<String, Facts>, Unreplayed> {
    let mut out = BTreeMap::new();
    for (group, r) in read {
        let given = bytes
            .get(group)
            .ok_or_else(|| Unreplayed::NotGiven(group.clone()))?;
        // The head read: other bytes, a later append's included, are another record, never replayed as this one.
        if pin(given) != r.sha256 {
            return Err(Unreplayed::NotPinned(group.clone()));
        }
        let record: Record =
            serde_json::from_slice(given).map_err(|_| Unreplayed::Unreadable(group.clone()))?;
        let facts = match by {
            By::Fold => facts_of(&fold(&record, at, &r.learned, r.caution).0),
            By::Facts => crate::facts(&super::read(&record, &r.learned, r.caution).0.slice, at),
        };
        out.insert(group.clone(), facts);
    }
    Ok(out)
}

/// The door's decision for `sent` on `lend` at `at`, each group's record by its exact bytes, read `by` the fold or by
/// [`crate::facts`] under its reader's memory and caution, kept whole: [`door::door_facts`] judged by the kernel.
pub fn decide(
    by: By,
    lend: &Lend,
    records: &BTreeMap<String, (Vec<u8>, Learned, Caution)>,
    sent: &Sent,
    at: i64,
) -> Result<Decided, Unreplayed> {
    let read: BTreeMap<String, Read> = (records.iter())
        .map(|(g, (bytes, learned, caution))| {
            let r = Read {
                sha256: pin(bytes),
                learned: learned.clone(),
                caution: *caution,
            };
            (g.clone(), r)
        })
        .collect();
    let bytes = (records.iter())
        .map(|(g, (b, ..))| (g.clone(), b.clone()))
        .collect();
    let facts = facts(by, &read, &bytes, at)?;
    let d = door::door_facts(lend, &facts, sent, at).map_err(Unreplayed::Unbuilt)?;
    let decision = k::inspect(&d.basis, &d.effect, &k::Evidence::default());
    let kept = Kept {
        by,
        lend: lend.clone(),
        sent: sent.clone(),
        at,
        read,
        answers: d.walk.groups.clone(),
        decision,
    };
    Ok(Decided { kept, walk: d.walk })
}

/// `kept`'s verdict recomputed from it and the record bytes it pins, by group: the kernel's own replay of the same
/// Basis and effect, which must give the judgment kept, whatever it was, read by what it was read by.
pub fn replay(kept: &Kept, bytes: &BTreeMap<String, Vec<u8>>) -> Result<k::Decision, Unreplayed> {
    let facts = facts(kept.by, &kept.read, bytes, kept.at)?;
    let d =
        door::door_facts(&kept.lend, &facts, &kept.sent, kept.at).map_err(Unreplayed::Unbuilt)?;
    // The command kept is the one judged: an exercise recorded for another command is another context.
    if d.effect.fingerprint() != kept.decision.exercise_fingerprint {
        return Err(Unreplayed::Kernel(k::ReplayError::ContextChanged));
    }
    let replayed = (kept.decision)
        .replay(&d.basis, &k::Evidence::default())
        .map_err(Unreplayed::Kernel)?;
    // The kernel holds a group's yes or no, not why: a reason kept is checked here, so none replays that wasn't given.
    let answers = &d.walk.groups;
    let otherwise = (answers.keys().chain(kept.answers.keys()))
        .find(|g| answers.get(*g) != kept.answers.get(*g));
    if let Some(group) = otherwise {
        return Err(Unreplayed::Answered(group.clone()));
    }
    Ok(replayed.decision)
}
