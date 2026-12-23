#!/usr/bin/env python3
"""Every check here fails on a planted fault: each plant edits one site, runs the one test named as its witness, and must
see that test fail on behaviour, never on a compile error. A site written `eudoxia:<path>` is in Eudoxia's sources, the
ones cargo resolved for this crate, whose walk this crate's suites witness.

By default it runs the plants a change can reach: those sited in a file changed since origin/main (committed, staged,
unstaged or untracked), those new or changed in this list, and the Eudoxia-sited ones when Cargo.lock's Eudoxia source
moved. A site or base it cannot resolve runs. `--all` runs every plant; `--list` names the selection and runs none; any
other argument runs only the plants whose label holds it.

Ported from Eudoxia's scripts/check_extensions.py at 5d0ee94: the plants sited in what moved here, or witnessed by a
suite that moved here, with their sites as they now are.
"""
from pathlib import Path
import ast
import json
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent.parent
cases = [
    # eudoxia:community/src/group/check.rs
    ("group: access: a page reads a lend's terms as binding every setting", 'eudoxia:community/src/group/check.rs', 'Some((l, g)) => Given::of_lend(facts, l, g, comes),',
     'Some(_) => Given::Whole,', 'access', 'a_group_rule_naming_only_some_members_binds_only_on_the_owners_yes'),
    ('group: readings that differ answered as the first', 'eudoxia:community/src/group/check.rs', '        Some(_) => unsure,',
     '        Some(d) => d.clone(),', 'group', 'every_group_vector_answers_as_frozen'),
    # eudoxia:community/src/group/door.rs
    ("group: access: an action the owner no longer offers let in by the group's yes", 'eudoxia:community/src/group/door.rs', 'part: Offered::Guests | Offered::Action',
     'part: Offered::Guests', 'access', 'an_unshared_thing_lets_no_one_in_seat_or_not'),
    ("group: access: one required authority's no let through", 'eudoxia:community/src/group/door.rs', 'Some(Answer::No { .. }) => (k::FactState::Refused(k::Reason::NoGrant), None),',
     'Some(Answer::No { .. }) => (k::FactState::Established, None),', 'access', 'a_unanimous_club_cannot_override_the_schools_refusal'),
    ("group: a group widens an offer: its range stands where the offer's most is dropped", 'eudoxia:community/src/group/door.rs', 'Some(Declared::Amount { most, .. })) => (k::FactState::Established, *most),',
     'Some(Declared::Amount { .. })) => (k::FactState::Established, None),', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: an absent decision counts as yes', 'eudoxia:community/src/group/door.rs', 'Some(Answer::Unknown { .. }) | None => (k::FactState::Missing, None),',
     'Some(Answer::Unknown { .. }) | None => (k::FactState::Established, None),', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: the group left out of the Required set', 'eudoxia:community/src/group/door.rs', 'for group in lend.requires.iter().chain(&lend.narrows) {',
     'for group in states.keys() {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: the lender's stated count of people at once ignored", 'eudoxia:community/src/group/door.rs', 'if let Some(n) = lend.offer.at_once {',
     'if let Some(n) = lend.offer.at_once.filter(|_| false) {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: the lender's unstated count of people at once read as none", 'eudoxia:community/src/group/door.rs', 'if let Some(n) = sent.using.everyone {',
     'if let n = sent.using.everyone.unwrap_or(0) {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: an offer's bytes unpinned", 'eudoxia:community/src/group/door.rs', '&Sha256::digest(&offer)',
     '&Sha256::digest(b"offer")', 'group_sweep', 'a_kept_decision_replays_from_the_bytes_it_pins_and_from_nothing_else'),
    # eudoxia:community/src/group/settings.rs
    ('group: a job written without takes is held enough', 'eudoxia:community/src/group/settings.rs', '    /// Holding it by one seat is enough; naming it still works.\n    Held,\n    /// Each request names it.\n    #[default]\n    Named,',
     '    /// Holding it by one seat is enough; naming it still works.\n    #[default]\n    Held,\n    /// Each request names it.\n    Named,', 'group', 'a_job_written_without_takes_is_named_with_each_request'),
    ('group: members lists met by union', 'eudoxia:community/src/group/settings.rs', 'Some(had) => had.intersection(m).cloned().collect(),',
     'Some(had) => had.union(m).cloned().collect(),', 'group', 'member_lists_in_force_meet_as_the_people_every_one_names'),
    ('group: a command spelled otherwise approves', 'eudoxia:community/src/group/settings.rs', '(approval.command.text() == text).then_some(approval.command)',
     'Some(approval.command)', 'group_commands', 'an_approval_is_its_one_spelling_and_names_are_words'),
    ('group: a value spelled otherwise read as the value', 'eudoxia:community/src/group/settings.rs', 'if read.as_ref().is_ok_and(|s| s.text() != text) {',
     'if false && read.as_ref().is_ok_and(|s| s.text() != text) {', 'group_spelling', 'any_other_spelling_of_a_value_reads_as_words'),
    ("group: a command's people kept in the order written", 'eudoxia:community/src/group/settings.rs', 'pub people: BTreeSet<String>,',
     'pub people: Vec<String>,', 'group_spelling', 'any_other_spelling_of_a_value_reads_as_words'),
    ('group: two encodings of one choice', 'eudoxia:community/src/group/settings.rs', '(approval.command.text() == text).then_some(approval.command)',
     'Some(approval.command)', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: two orders of one choice of people', 'eudoxia:community/src/group/settings.rs', 'pub people: BTreeSet<String>,',
     'pub people: Vec<String>,', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: sanctions: a rung bounds no length', 'eudoxia:community/src/group/settings.rs', '!step.until().is_some_and(long)',
     'true', 'sanctions', 'dana_leaves_the_printer_hot'),
    # eudoxia:community/src/group/walk.rs
    ('who decides a lend left unsaid by the walk', 'eudoxia:community/src/group/walk.rs', 'decides: handed(decides(lend), lend, states),',
     'decides: Vec::new(),', 'access', 'who_decides_each_part_of_a_lend_is_said_before_any_rule'),
    ("a group's door and turns said the owner's", 'eudoxia:community/src/group/walk.rs', '_ => given.because("", Some(kind)),',
     '_ => None,', 'access', 'who_decides_each_part_of_a_lend_is_said_before_any_rule'),
    ("a required group's jobs said the owner's", 'eudoxia:community/src/group/walk.rs', 'Kind::Job => given.jobs_because("", required),',
     'Kind::Job => given.because("", Some(Kind::Job)),', 'access', 'who_decides_each_part_of_a_lend_is_said_before_any_rule'),
    ("guests at once said as members'", 'eudoxia:community/src/group/walk.rs', 'let comes_as = comes.unwrap_or(Comes::Member);',
     'let comes_as = Comes::Member;', 'access', 'who_decides_each_part_of_a_lend_is_said_before_any_rule'),
    ("a required group's approvals said in its main room", 'eudoxia:community/src/group/walk.rs', 'Some(Because::Required), Some(COMMANDS)));',
     'Some(Because::Required), None));', 'access', 'who_decides_each_part_of_a_lend_is_said_before_any_rule'),
    ('group: a door yes on readings that differ on why', 'eudoxia:community/src/group/walk.rs', 'let alike = yeses.iter().all(|(_, _, s, _)| *s == seats);',
     'let alike = true;', 'access', 'two_different_appointments_for_the_same_person'),
    ('group: delegation: a handing of one kind unbinds another', 'eudoxia:community/src/group/walk.rs', 'h.from <= since && inside(h)',
     'h.from <= i64::MAX && inside(h)', 'access', 'a_handing_reaches_only_what_is_put_from_when_it_holds'),
    ('group: delegation: a handing ignored', 'eudoxia:community/src/group/walk.rs', 'if let Some(handed) = kind.and_then(|k| handed.binds(act, k)) {',
     'if let Some(handed) = kind.and_then(|k| handed.binds(act, k)).filter(|_| false) {', 'access', 'a_labs_rule_within_what_the_house_handed_it_binds'),
    ("group: delegation: a room's say read beyond what it was handed", 'eudoxia:community/src/group/walk.rs', 'return handed.then_some(Because::Delegated);',
     'return Some(Because::Delegated);', 'access', 'a_labs_rule_beyond_what_the_house_handed_it_is_said_naming_the_house'),
    ("group: delegation: who decides a handed question said the group's", 'eudoxia:community/src/group/walk.rs', '            d.because = Some(Because::Delegated);\n',
     '            d.because = Some(Because::Delegated);\n            d.holder = Holder::Group { group: group.clone(), room: None };\n', 'access', 'a_labs_rule_within_what_the_house_handed_it_binds'),
    ("group: delegation: another room's question said not given", 'eudoxia:community/src/group/walk.rs', 'Some(k)) if handed.binds(act, k).is_some() => {\n                Unenforced::OtherRoom',
     'Some(k)) if handed.binds(act, k).is_some() => {\n                Unenforced::NotGiven', 'access', 'a_labs_rule_beyond_what_the_house_handed_it_is_said_naming_the_house'),
    ("group: delegation: a room's handing to itself left unsaid", 'eudoxia:community/src/group/walk.rs', 'Some(Value::Delegates(_)) if !given.handed_above(&h.act) => {',
     'Some(Value::Delegates(_)) if false && !given.handed_above(&h.act) => {', 'access', 'a_labs_rule_beyond_what_the_house_handed_it_is_said_naming_the_house'),
    ("group: delegation: a room's past decisions read as of now", 'eudoxia:community/src/group/walk.rs', 'match self.at(kind, since) {',
     'match self.at(kind, i64::MAX) {', 'access', 'taking_back_what_the_house_handed_the_lab_ends_its_power_not_its_decisions'),
    ('group: delegation: a group hands on what it never decided', 'eudoxia:community/src/group/walk.rs', '.retain(|(k, ..)| floor.contains(k) || kinds.contains(k));',
     '.retain(|_| true);', 'access', 'the_house_cannot_hand_the_lab_what_the_lend_never_gave_it'),
    ('group: delegation: a handing beyond the group left unsaid', 'eudoxia:community/src/group/walk.rs', 'false => vec![(Part::Delegates, None, NotGiven)],',
     'false => vec![],', 'access', 'the_house_cannot_hand_the_lab_what_the_lend_never_gave_it'),
    ('group: access: a seat on someone outside the house said for want of a ladder', 'eudoxia:community/src/group/walk.rs', '                Some(Value::Seat(_)) if h.standing == Standing::Said => {\n                    vec![(Part::Seat, None, Unenforced::NotMember)]\n                }\n',
     '', 'access', 'a_job_given_to_someone_outside_the_group_is_said_not_enforced'),
    ('group: access: what binds left unsaid', 'eudoxia:community/src/group/walk.rs', '                bound.extend(binding);',
     '                let _ = binding;', 'access', 'each_rule_that_binds_says_why'),
    ("group: access: the owner's yes said as the lend's gift", 'eudoxia:community/src/group/walk.rs', '_ if yes.contains(act) => Some(Because::OwnersYes),',
     '_ if yes.contains(act) => Some(Because::Given),', 'access', 'each_rule_that_binds_says_why'),
    ("group: access: a turn said to be the group's door", 'eudoxia:community/src/group/walk.rs', 'Some(Kind::Most) if has(floor) => Some(Because::Turns),',
     'Some(Kind::Most) if has(floor) => Some(Because::Door),', 'access', 'each_rule_that_binds_says_why'),
    ('group: access: the door never enforces jobs', 'eudoxia:community/src/group/walk.rs', '            false => self.because(act, Some(Kind::Job)),',
     '            false => None,', 'access', 'the_printer_table'),
    ("group: access: the owner's limit said to be the group's to change", 'eudoxia:community/src/group/walk.rs', '            holder: Holder::Owner {\n                key: lend.lender.clone(),\n            },',
     '            holder: Holder::Group {\n                group: lend.narrows.iter().next().cloned().unwrap_or_default(),\n                room: None,\n            },', 'access', 'the_printer_table'),
    ("group: access: a job's holder let past the group's own most", 'eudoxia:community/src/group/walk.rs', '    j.findings.extend(seated);\n    j\n}',
     '    if granted {\n        j.findings.retain(|f| !matches!(f.stage, Stage::Over | Stage::Units));\n    }\n    j.findings.extend(seated);\n    j\n}', 'access', 'a_jobs_holder_is_held_to_the_groups_own_most'),
    ("group: access: the owner's yes to a job never read", 'eudoxia:community/src/group/walk.rs', 'let yes = owners_yes(facts, &lend.lender).collect();',
     'let yes = owners_yes(facts, &lend.lender).filter(|_| false).collect();', 'access', 'taking_back_a_gift_ends_the_power_not_the_decision'),
    ('group: access: a group decides at once for its own members by default', 'eudoxia:community/src/group/walk.rs', '[Kind::NoGuests, Kind::Most].into()',
     '[Kind::NoGuests, Kind::Most, Kind::AtOnce].into()', 'access', 'a_group_decides_its_door_and_turns_and_a_shrink_only_where_given'),
    ('group: access: a refusal names no room for a missing approval', 'eudoxia:community/src/group/walk.rs', 'Refused::Unapproved => group(Some(String::from(COMMANDS))),',
     'Refused::Unapproved => group(None),', 'access', 'the_school_and_the_club_must_both_agree'),
    ('group: access: an approval for one project covers another', 'eudoxia:community/src/group/walk.rs', ' && (k.min..=k.max).contains(&q.value)',
     '', 'access', 'an_approval_for_another_project_does_not_fill_the_gap'),
    ('group: access: a keyed approval covers an amount whose key is unnamed', 'eudoxia:community/src/group/walk.rs', 'q.key == Some(k.name.as_str())',
     'q.key.is_none_or(|n| n == k.name)', 'access', 'a_keyed_approval_covers_only_the_key_it_names'),
    ('group: the active set judged by its first job only', 'eudoxia:community/src/group/walk.rs', 'for a in r.jobs {',
     'for a in r.jobs.iter().take(1) {', 'group', 'the_active_set_is_judged_whole_before_any_grant'),
    ('group: a together never required', 'eudoxia:community/src/group/walk.rs', '.filter(|x| x.jobs.contains(&j.name))',
     '.filter(|x| false && x.jobs.contains(&j.name))', 'group', 'every_group_vector_answers_as_frozen'),
    ('group: a most in another unit read as this one', 'eudoxia:community/src/group/walk.rs', '            Some(q) if q.unit == m.unit && q.value <= m.value => {\n                j.most',
     '            Some(q) if q.value <= m.value => {\n                j.most', 'group', 'a_unit_other_than_the_one_agreed_is_unreadable_never_converted'),
    ("group: the group's most read above the owner's", 'eudoxia:community/src/group/walk.rs', 'let m = owner.into_iter().chain(group).min()?;',
     'let m = group.or(owner)?;', 'group', 'every_group_vector_answers_as_frozen'),
    ('group: a guest let in where the group shuts guests out', 'eudoxia:community/src/group/walk.rs', 'if l.no_guests && r.comes == Comes::Guest {',
     'if false && l.no_guests && r.comes == Comes::Guest {', 'group', 'every_group_vector_answers_as_frozen'),
    ("group: what can't be known answered anyway", 'eudoxia:community/src/group/walk.rs', 'Given::Whole => !u.commands && sets(u.thing.as_ref(), thing),',
     'Given::Whole => false,', 'group', 'every_group_vector_answers_as_frozen'),
    ('group: a pin to a seat no longer held stands', 'eudoxia:community/src/group/walk.rs', '.ok_or(Reason::StaleActivation),',
     '.or_else(|| held.first().map(|s| alloc::vec![seated(s)])).ok_or(Reason::StaleActivation),', 'group', 'every_group_vector_answers_as_frozen'),
    ('group: a seat from a replaced revision joins the new one', 'eudoxia:community/src/group/walk.rs', '    if mixed {',
     '    if false && mixed {', 'group', 'every_group_vector_answers_as_frozen'),
    ('group: an unreadable setting in force ignored', 'eudoxia:community/src/group/walk.rs', 'if h.value.is_none() && sets(h.thing.as_ref(), thing)',
     'if false && h.value.is_none() && sets(h.thing.as_ref(), thing)', 'group', 'every_group_vector_answers_as_frozen'),
    ("group: another member's seat holds the job", 'eudoxia:community/src/group/walk.rs', '.filter(|(_, m)| *m == k)',
     '.filter(|_| true)', 'group_rbac', 'check_is_core_rbac_on_every_small_state_up_to_renaming'),
    ('group: holding enough where the job says each change names it', 'eudoxia:community/src/group/walk.rs', 'let implied = j.takes == super::Takes::Held && held.len() == 1;',
     'let implied = held.len() == 1;', 'group_rbac', 'check_is_core_rbac_on_every_small_state_up_to_renaming'),
    ("group: a group's stated count of its people at once ignored", 'eudoxia:community/src/group/walk.rs', 'Some(&k) if k > u32::from(n.get()) => {',
     'Some(&k) if false && k > u32::from(n.get()) => {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: a group's unstated count of its people at once read as none", 'eudoxia:community/src/group/walk.rs', 'match using.ours.get(c.group) {',
     'match using.ours.get(c.group).or(Some(&0)) {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a guest let in where the lender welcomes none', 'eudoxia:community/src/group/walk.rs', 'if r.comes == Comes::Guest && !offer.guests {',
     'if false {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a guest let in where the group agreed none', 'eudoxia:community/src/group/walk.rs', 'if l.no_guests && r.comes == Comes::Guest {',
     'if false && l.no_guests && r.comes == Comes::Guest {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: by hand, a group's unstated count read as none", 'eudoxia:community/src/group/walk.rs', 'match using.ours.get(c.group) {',
     'match using.ours.get(c.group).or(Some(&0)) {', 'group_sweep', 'people_at_once_and_guests_are_judged_from_the_counts_stated'),
    ('group: by hand, a guest let in where the group agreed none', 'eudoxia:community/src/group/walk.rs', 'if l.no_guests && r.comes == Comes::Guest {',
     'if false && l.no_guests && r.comes == Comes::Guest {', 'group_sweep', 'people_at_once_and_guests_are_judged_from_the_counts_stated'),
    ('group: a limit part the lend leaves with its owner applied', 'eudoxia:community/src/group/walk.rs', '_ if acts.contains(act) || has(kinds) =>',
     '_ if true =>', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a limit the lend gives by its act dropped', 'eudoxia:community/src/group/walk.rs', '_ if acts.contains(act) || has(kinds) =>',
     '_ if has(kinds) =>', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a lend giving nothing more read as giving every kind', 'eudoxia:community/src/group/walk.rs', '[Kind::NoGuests, Kind::Most].into()',
     '[Kind::NoGuests, Kind::Most, Kind::Members, Kind::AtOnce].into()', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a limit part passed but not bound left unsaid', 'eudoxia:community/src/group/walk.rs', '                    None => out.insert(Unbound {\n                        group,\n                        act,\n                        part,\n                        why,\n                    }),',
     '                    None => {\n                        let _ = why;\n                        false\n                    }', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a job in force dropped from the report', 'eudoxia:community/src/group/walk.rs', 'vec![(Part::Job, given.jobs_because(&h.act, required), why)]',
     'vec![]', 'group_sweep', 'every_setting_in_force_is_bound_or_said'),
    ('group: a job the lend leaves with its owner taken as bound, unenforced', 'eudoxia:community/src/group/walk.rs', 'vec![(Part::Job, given.jobs_because(&h.act, required), why)]',
     'vec![(Part::Job, Some(Because::Given), why)]', 'group_sweep', 'every_setting_in_force_is_bound_or_said'),
    ("group: a seat said on every thing, not its job's", 'eudoxia:community/src/group/walk.rs', 'Some(Value::Seat(s)) => job(&s.job),',
     'Some(Value::Seat(_)) => None,', 'group_sweep', 'every_setting_in_force_is_bound_or_said'),
    ("group: a refusal names a part that didn't refuse", 'eudoxia:community/src/group/walk.rs', 'setting(act, Part::Members),',
     'setting(act, Part::NoGuests),', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a refusal says only what one reading kept it out by', 'eudoxia:community/src/group/walk.rs', '        Answer::No { .. } => {',
     '        Answer::No { .. } if false => {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: delegation: a group shrinks a member's offer without their yes", 'eudoxia:community/src/group/walk.rs', '        if comes == Comes::Guest {\n',
     '        if true {\n', 'group_sweep', 'a_groups_door_and_turns_bind_always_and_a_shrink_only_on_the_lenders_yes'),
    ("group: delegation: the lender's yes ignored", 'eudoxia:community/src/group/walk.rs', 'let yes = owners_yes(facts, &lend.lender).collect();',
     'let yes = owners_yes(facts, &lend.lender).filter(|_| false).collect();', 'group_sweep', 'a_groups_door_and_turns_bind_always_and_a_shrink_only_on_the_lenders_yes'),
    ('group: delegation: a door setting dropped for guests', 'eudoxia:community/src/group/walk.rs', '[Kind::NoGuests, Kind::Most].into()',
     '[Kind::Most].into()', 'group_sweep', 'a_groups_door_and_turns_bind_always_and_a_shrink_only_on_the_lenders_yes'),
    ("group: delegation: a turn held back without the lender's yes", 'eudoxia:community/src/group/walk.rs', '[Kind::NoGuests, Kind::Most].into()',
     '[Kind::NoGuests].into()', 'group_sweep', 'a_groups_door_and_turns_bind_always_and_a_shrink_only_on_the_lenders_yes'),
    ("group: delegation: someone else's assent counted as the lender's", 'eudoxia:community/src/group/walk.rs', '.filter(move |(_, d)| d.yes.contains(owner))',
     '.filter(move |(_, d)| !d.yes.is_empty())', 'group_sweep', 'a_groups_door_and_turns_bind_always_and_a_shrink_only_on_the_lenders_yes'),
    ('group: a setting outside the house on the thing left unsaid', 'eudoxia:community/src/group/walk.rs', 'vec![(Part::OutsideHouse, None, Unenforced::OutsideHouse)]',
     'vec![]', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: an approval covers only the verb the code knows', 'eudoxia:community/src/group/walk.rs', '&& r.op == Some(c.verb.as_str())',
     '&& r.op == Some(c.verb.as_str()) && c.verb == "set"', 'group_sweep', 'an_operation_and_unit_no_code_names_are_approved_and_narrowed'),
    ('group: sanctions: a pause lets in whom it keeps out, at the door and on the page', 'eudoxia:community/src/group/walk.rs', '            Step::Pause { .. } => {\n                let f = finding(Stage::Sanctioned, refused, refuse(Reason::Sanctioned));\n                j.findings.push(f);\n            }',
     '            Step::Pause { .. } => {}', 'sanctions', 'dana_leaves_the_printer_hot'),
    ('group: sanctions: an amount over a lower most let in', 'eudoxia:community/src/group/walk.rs', '                    Some(q) if q.unit == m.unit && q.value <= m.value => {\n                        j.most',
     '                    Some(_) => {\n                        j.most', 'sanctions', 'a_lower_most_refuses_over_it_and_binds_only_where_the_layer_says'),
    ('group: sanctions: a sanction binds where the lend gives none and its owner said no yes', 'eudoxia:community/src/group/walk.rs', '&& c.given.binds(&h.act, Some(Kind::Sanction)) =>',
     '&& (true || c.given.binds(&h.act, Some(Kind::Sanction))) =>', 'sanctions', 'a_lower_most_refuses_over_it_and_binds_only_where_the_layer_says'),
    # eudoxia:src/derivation.rs
    ("story: a proposed holder's own signature counts", 'eudoxia:src/derivation.rs', '&& !issuer.is_some_and(|key| issuers.contains(&key))',
     '&& false && !issuer.is_some_and(|key| issuers.contains(&key))', 'scenarios', 'a_helper_that_proposes_itself_into_a_seat_gets_nothing_until_everyone_in_it_accepts'),
    # src/canon.rs
    ('a seat the house took back still signs', 'src/canon.rs', 'g.held_at(at) && g.scope.covers(&binding.scope)',
     'g.scope.covers(&binding.scope)', 'canon_seats', 'the_houses_majority_takes_back_a_seat_it_gave_over_its_holders_no'),
    ('canon raw source identity before lossy dedup', 'src/canon.rs', 'Act::new(act.kind.clone(), act.ts_unix, act.actor.clone()).id != act.id',
     'false', 'canon_sources', 'rewritten_content_id_is_not_an_authenticated_source'),
    ('canon signature variants before lossy dedup', 'src/canon.rs', '.is_some_and(|old| *old != value)',
     '.is_some_and(|old| false && *old != value)', 'canon_sources', 'conflicting_signature_variants_cannot_be_lost_by_short_id_deduplication'),
    ('canon full pin not short ID', 'src/canon.rs', 'digest: pin.as_bytes().to_vec(),',
     'digest: grant.act.as_str().as_bytes().to_vec(),', 'canon_sources', 'canonical_full_pins_and_exact_duplicates_survive_before_short_id_log_construction'),
    ('story: whoever holds any seat signs for every seat', 'src/canon.rs', 'g.held_at(at) && g.scope.covers(&binding.scope)',
     'g.held_at(at)', 'scenarios', 'some_doors_need_more_than_one_yes'),
    ('story: someone who left a seat in the record still holds it', 'src/canon.rs', 'g.held_at(at) && g.scope.covers(&binding.scope)',
     'g.scope.covers(&binding.scope)', 'scenarios', 'the_house_changes_the_book_and_the_same_ask_gets_the_new_answer'),
    # src/group.rs
    ('group: delegation: a room handing itself a question', 'src/group.rs', 'if !placed(&p.act).as_ref().is_none_or(above) {',
     'if false {', 'access', 'a_labs_rule_beyond_what_the_house_handed_it_is_said_naming_the_house'),
    ("group: delegation: a room's own handing read as from above", 'src/group.rs', 'p.over(Some(&room), false) == Ok(canon_core::Decides::Placed)',
     'p.covers(&room)', 'access', 'a_labs_rule_beyond_what_the_house_handed_it_is_said_naming_the_house'),
    ('group: delegation: taking a handing back never ends it', 'src/group.rs', '.filter(|q| q.removes.as_ref() == Some(&p.act) || q.replaces.contains(&p.act))',
     '.filter(|_| false)', 'access', 'taking_back_what_the_house_handed_the_lab_ends_its_power_not_its_decisions'),
    ('group: delegation: a handing read as reaching a room outside it', 'src/group.rs', '.filter(|a| placed(a).is_some_and(|x| room.covers(&x)))',
     '.filter(|a| placed(a).is_some())', 'access', 'a_rule_from_a_room_beside_the_one_handed_the_question_is_said'),
    ("group: delegation: a person's first answer read as their latest", 'src/group.rs', 'if latest.get(by).is_none_or(|(at, _)| a.at >= *at) {',
     'if latest.get(by).is_none_or(|(at, _)| a.at < *at) {', 'access', 'a_group_rule_naming_only_some_members_binds_only_on_the_owners_yes'),
    ('group: access: the walk over JSON drops what is missing', 'src/group.rs', 'Call::Walk { lend, states, sent } => serde_json::json!(walk(&lend, &states, &sent)),',
     'Call::Walk { lend, states, sent } => serde_json::json!(Walk { missing: Vec::new(), ..walk(&lend, &states, &sent) }),', 'access', 'the_walk_is_plain_data_over_json'),
    ('group: the JSON a page calls checks a use without its jobs', 'src/group.rs', 'Call::Check { state, offer, use_ } => serde_json::json!(check(&state, &offer, &use_)),',
     'Call::Check { state, offer, use_ } => serde_json::json!(check(&state, &offer, &Use { jobs: Vec::new(), ..use_ })),', 'group', 'every_group_vector_answers_as_frozen'),
    # src/group/fold.rs
    ('group: a command placed in two rooms at once counted in one', 'src/group/fold.rs', '(rooms.len() == 1)',
     '(!rooms.is_empty())', 'access', 'no_command_without_a_unique_initial_room'),
    ('group: access: a seat on someone outside the house silently ended', 'src/group/fold.rs', '            f.held = Some(Why::NotMember);\n',
     '', 'access', 'a_job_given_to_someone_outside_the_group_is_said_not_enforced'),
    ("group: access: a seat outlives its member's leaving", 'src/group/fold.rs', '(None, true) if lapsed || left => Standing::Ended,',
     '(None, true) if lapsed => Standing::Ended,', 'access', 'the_printer_table'),
    ('group: access: a seat restored on return', 'src/group/fold.rs', 'away(since) || away(at) || moments.any(away)',
     'away(at)', 'access', 'a_seat_ends_when_its_member_leaves_and_is_not_restored_on_return'),
    ('group: access: a seat restored on a return before the reading', 'src/group/fold.rs', 'away(since) || away(at) || moments.any(away)',
     'away(since) || away(at)', 'access', 'a_seat_ends_when_its_member_leaves_and_is_not_restored_on_return'),
    ("group: disputes: a room ends the house's rule on its own say", 'src/group/fold.rs', '            p.room = room;',
     '            let _ = room;', 'disputes', 'a_room_never_ends_the_houses_rule_on_its_own_say'),
    ("group: disputes: an appeal placed in the house's room left to the room it appeals", 'src/group/fold.rs', '        return Some(None);',
     '        return Some(target.cloned());', 'disputes', 'ana_appeals_mos_ruling_and_the_house_takes_the_room_back'),
    ('group: disputes: an appeal decided by the house wherever it is placed', 'src/group/fold.rs', '                [] => target,',
     '                [] => None,', 'disputes', 'an_appeal_left_in_mos_room_is_his_to_decide'),
    ('group: disputes: a ruling never lapses', 'src/group/fold.rs', '        Value::Limit(l) => l.until,',
     '        Value::Limit(_) => None,', 'disputes', 'a_ruling_lapses_at_its_end_by_the_recheck_alone'),
    ('group: disputes: a removal placed below what it ends read as unplaced', 'src/group/fold.rs', '        Err(_) => None,\n    }',
     '        Err(_) => Some(target.cloned()),\n    }', 'disputes', 'a_removal_placed_below_what_it_ends_is_set_aside'),
    ('group: canon asked to count from the second after a proposal was put', 'src/group/fold.rs', 'canon_institution::asked(act, scope, filed)',
     'canon_institution::asked(act, scope, filed + 1)', 'group', 'every_group_vector_answers_as_frozen'),
    ("group: an answer in its proposal's second shown as none", 'src/group/fold.rs', '    said >= filed\n',
     '    said > filed\n', 'group', 'a_yes_dated_before_its_proposal_is_no_answer_and_one_in_its_second_is'),
    ('group: an answer dated before its proposal shown as counted', 'src/group/fold.rs', '    said >= filed\n',
     '    true\n', 'group', 'a_yes_dated_before_its_proposal_is_no_answer_and_one_in_its_second_is'),
    ('group: a proposal filed before its scope had a procedure counts', 'src/group/fold.rs', '.filter(|r| r.since < t && !self.lapsed(r, t))',
     '.filter(|r| !self.lapsed(r, t))', 'group', 'a_proposal_filed_before_its_scope_has_a_procedure_never_counts'),
    ('group: one submission counted twice', 'src/group/fold.rs', '&& decider.open(&puts, &fates, j, filed)',
     '&& false', 'group', 'one_submission_counts_once_and_an_identical_one_after_it_is_resolved_counts_afresh'),
    ("group: a writer's own waiting proposal withdrawn only by agreement", 'src/group/fold.rs', '            fates[i].agreed = Some(filed);\n            continue;\n',
     '', 'group', 'every_group_vector_answers_as_frozen'),
    ('group: an agreed removal ends nothing', 'src/group/fold.rs', 'Some(t) => find(t).map(|t| (t, Why::Withdrawn)).into_iter().collect(),',
     'Some(_) => Vec::new(),', 'group', 'two_holders_one_seated_again_while_a_use_is_in_flight'),
    ('group: a replacement leaves what it replaces in force', 'src/group/fold.rs', '.map(|o| (o, Why::Superseded))',
     '.map(|o| (o, Why::Superseded)).filter(|_| false)', 'group', 'a_unit_other_than_the_one_agreed_is_unreadable_never_converted'),
    ('group: an acceptance from before the seat was agreed counts', 'src/group/fold.rs', 'a.actor == actor && since <= a.ts_unix && a.ts_unix <= at',
     'a.actor == actor && a.ts_unix <= at', 'group', 'acceptance_starts_a_seat_only_where_the_job_says_so'),
    ("group: a writer's lost newest entry never a gap", 'src/group/fold.rs', '.filter(|(_, (_, id))| !ids.contains(id))',
     '.filter(|(_, (_, id))| false && !ids.contains(id))', 'group', 'complete_hole_complete_and_a_rollback_remembered_across_a_restart'),
    ('group: a hole once rules are written holds nothing', 'src/group/record.rs', 'let holds = !complete && (caution == super::Caution::Strict || wrote);',
     'let holds = false && wrote;', 'group', 'a_hole_holds_once_the_group_has_written_rules_or_always_under_strict'),
    ('group: the evidence leaves out the gaps', 'src/group/fold.rs', 'hash.update(serde_json::to_vec(gaps).expect("gaps serialize"));',
     'hash.update(b"[]");', 'group', 'complete_hole_complete_and_a_rollback_remembered_across_a_restart'),
    ("group: the evidence reads each entry's id, not what it says", 'src/group/fold.rs', 'let bytes = serde_json::to_vec(e).expect("an entry serializes");',
     'let bytes = serde_json::to_vec(&e.id).expect("an entry serializes");', 'group', 'evidence_covers_each_entry_s_content_not_only_its_id'),
    ("group: an entry hashed by its id alone, against the record's own JSON", 'src/group/fold.rs', 'let bytes = serde_json::to_vec(e).expect("an entry serializes");',
     'let bytes = serde_json::to_vec(&e.id).expect("an entry serializes");', 'group', 'the_evidence_is_the_record_and_what_was_learned_as_one_json'),
    ('group: a line by an actor a gap names read on', 'src/group/fold.rs', ' && !named.contains(&e.actor)',
     '', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: a correction read on', 'src/group/fold.rs', ' && e.corrects.is_none()',
     '', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: a proposal withdrawn while it waited carries at its deadline', 'src/group/fold.rs', '                && *ended < agreed\n',
     '                && false && *ended < agreed\n', 'group', 'a_proposal_withdrawn_while_it_waits_never_carries'),
    ("group: a rule's line read on", 'src/group/fold.rs', '!super::rules(e, app) && ',
     '', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: the evidence not read on', 'src/group/fold.rs', '    folded.state.evidence = folded.seen.close(&record.spans, &folded.gaps, &folded.next);\n',
     '', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: the newest entries not read on', 'src/group/fold.rs', '    folded.next.went_on(again.iter());\n',
     '', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: read on from the end, not where the record differs', 'src/group/fold.rs', '    if !folded.seen.back_to(from) {\n        return None;\n    }\n',
     '', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: read on past an entry never read', 'src/group/fold.rs', 'let after = folded.whole && from <= folded.seen.entries;',
     'let after = folded.whole;', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ("group: read on from a record a fork's line was put back in", 'src/group/fold.rs', 'let after = folded.whole && from',
     'let after = from', 'group', 'a_fork_seen_is_never_resolved_by_a_copy_that_drops_one_branch'),
    ('group: forks not remembered', 'src/group/fold.rs', '    next.forked(&entries, &gaps);\n',
     '', 'group', 'a_fork_seen_is_never_resolved_by_a_copy_that_drops_one_branch'),
    ("group: a fork's line gone not read as seen", 'src/group/fold.rs', 'let back = next.restored(&entries);',
     'let back: Vec<Entry> = Vec::new();', 'group', 'a_fork_seen_is_never_resolved_by_a_copy_that_drops_one_branch'),
    ('group: a fork seen not told again', 'src/group/fold.rs', '                gaps.push(RecordGap::SequenceFork {',
     '                drop(RecordGap::SequenceFork {', 'group', 'a_fork_seen_is_never_resolved_by_a_copy_that_drops_one_branch'),
    ("group: a room's term end never read again", 'src/group/fold.rs', '.chain(terms)',
     '.chain(terms.filter(|_| false))', 'group', 'a_room_given_for_a_term_is_read_again_the_second_it_ends'),
    ('group: a term read again a second late', 'src/group/fold.rs', 'h.checked_add(1)',
     'h.checked_add(2)', 'group', 'a_room_given_for_a_term_is_read_again_the_second_it_ends'),
    ("group: a place's end in the house never read again", 'src/group/fold.rs', 'ActKind::Grant { horizon, .. } => horizon',
     'ActKind::Grant { horizon, .. } if !members.contains(a) => horizon', 'group', 'a_seat_is_read_again_the_second_its_members_place_ends'),
    ("group: a room's grant done waiting never read again", 'src/group/fold.rs', '.chain(waits)',
     '.chain(waits.filter(|_| false))', 'group', 'a_room_asked_under_a_wait_is_read_again_when_the_wait_ends'),
    ("group: a proposal's wait never read again", 'src/group/fold.rs', '                deadlines.extend(out.deadline);',
     '                let _ = &out.deadline;', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ("group: a change of procedure's wait never read again", 'src/group/fold.rs', '            deadlines.extend(out.deadline);\n        }\n        proposals.push(out);\n    }\n    let procedures',
     '            let _ = &out.deadline;\n        }\n        proposals.push(out);\n    }\n    let procedures', 'group', 'a_change_of_procedure_under_a_wait_is_read_again_when_the_wait_ends'),
    ('group: read on past a recheck', 'src/group/fold.rs', 'let fresh = state.at <= at && state.recheck.is_none_or(|r| at < r);',
     'let fresh = state.at <= at;', 'group', 'a_record_read_on_from_its_fold_answers_as_the_whole_folded_anew'),
    ('group: those still waited on read from every answer ever written', 'src/group/fold.rs', '.filter(|a| counts.contains(&a.id) && answers_at(a.ts_unix, filed))',
     '.filter(|a| true || counts.contains(&a.id) && answers_at(a.ts_unix, filed))', 'group', 'a_yes_taken_back_leaves_its_writer_waited_on_and_either_fresh_yes_carries_it'),
    ('group: a yes taken back still counted', 'src/group/fold.rs', '        .filter(|a| !took.contains_key(a.id.as_str()))\n',
     '        .filter(|a| !took.contains_key(a.id.as_str()))\n        .filter(|a| !matches!(a.kind, ActKind::Revert { .. }))\n', 'group', 'a_yes_corrected_before_agreement_is_removed_and_after_it_reverses_nothing'),
    ("group: a proposal's own record left without the undoings of its answers", 'src/group/fold.rs', '            .chain(undoings)\n',
     '            .chain(Vec::<&Act>::new())\n', 'group', 'a_yes_taken_back_leaves_its_writer_waited_on_and_either_fresh_yes_carries_it'),
    ('group: whose computer wrote a proposal not said', 'src/group/fold.rs', 'p.via = via.get(&p.act).cloned();',
     'p.via = None;', 'group', 'the_state_holds_every_proposal_and_answer_the_page_shows'),
    ('group: a rule in prose said without whom it waits on', 'src/group/fold.rs', 'decider.pending(&mut out, (a, scope, a.ts_unix), rule, &electorate, &answers);',
     'let _ = (rule, &electorate);', 'group', 'the_state_holds_every_proposal_and_answer_the_page_shows'),
    ('group: a change of how the group decides left out', 'src/group/fold.rs', '                rule: adopted,\n                scope,\n                ..\n            } => {',
     '                rule: adopted,\n                scope,\n                ..\n            } if false => {', 'group', 'the_state_holds_every_proposal_and_answer_the_page_shows'),
    ('group: an answer said without its reason', 'src/group/fold.rs', 'because: s.position.because.clone(),',
     'because: String::new(),', 'group', 'the_state_holds_every_proposal_and_answer_the_page_shows'),
    ('group: answers the readings tell apart make a proposal unsure', 'src/group/fold.rs', 'let bare = |p: &Proposal| Proposal {\n            answers: Vec::new(),\n            ..p.clone()\n        };',
     'let bare = |p: &Proposal| p.clone();', 'group', 'an_answer_the_readings_tell_apart_leaves_a_proposal_as_all_of_them_hold_it'),
    ('group: an answer one reading alone holds said', 'src/group/fold.rs', '.filter(every)',
     '.filter(|_| true)', 'group', 'an_answer_the_readings_tell_apart_leaves_a_proposal_as_all_of_them_hold_it'),
    ('group: an unsure proposal said without the answers every reading holds', 'src/group/fold.rs', '                replaced_by: None,\n                answers,\n',
     '                replaced_by: None,\n                answers: Vec::new(),\n', 'group', 'the_state_holds_every_proposal_and_answer_the_page_shows'),
    ("group: one person's revert undoes a procedure", 'src/group/fold.rs', '_ if undoes_procedure(a) => Aside::UndoesProcedure,',
     '_ if false && undoes_procedure(a) => Aside::UndoesProcedure,', 'group', 'a_procedure_is_never_undone_by_one_persons_revert_or_supersession'),
    ('group: a yes dated before a change of procedure counts', 'src/group/fold.rs', 'canon_institution::asked(act, scope, filed)',
     'canon_institution::asked(act, scope, i64::MIN)', 'group', 'a_change_of_procedure_is_decided_once_from_when_it_was_put'),
    ("group: a command's wait counted from its writing, not its placing", 'src/group/fold.rs', '}) => (held.iter().filter(placing).map(|p| p.ts_unix)).fold(a.ts_unix, i64::max),',
     '}) => (held.iter().filter(placing).map(|p| p.ts_unix)).fold(a.ts_unix, i64::min),', 'group', 'a_command_waits_from_when_it_is_put_to_the_room'),
    ('group: someone not in the group puts a proposal', 'src/group/fold.rs', '                _ if !holds(p.act, scope, t) => Some(NoEffect::NotHolder),',
     '                _ if !holds(p.act, scope, t) => None,', 'group', 'only_who_belongs_puts_a_proposal'),
    ('group: whose yes could carry it leaves out who said no', 'src/group/fold.rs', 'Some(pull) => *pull != canon_core::Pull::Toward,',
     'Some(_) => false,', 'group', 'whose_yes_could_carry_it_names_who_said_no_and_their_turn_carries_it'),
    ('group: whose yes could carry it leaves out the proposer after their own no', 'src/group/fold.rs', 'Some(pull) => *pull != canon_core::Pull::Toward,',
     'Some(pull) => *pull != canon_core::Pull::Toward && Some(**a) != writer,', 'group', 'whose_yes_could_carry_it_names_who_said_no_and_their_turn_carries_it'),
    ('group: a second vote counts answers from before it opened', 'src/group/fold.rs', '.filter(|a| first || a.ts_unix > since)',
     '.filter(|_| true)', 'group', 'a_second_vote_waits_on_those_yet_to_answer_it_not_on_who_answered_the_first'),
    ("group: a proposal its writer's yes in a second vote", 'src/group/fold.rs', 'let writer = first.then_some(p.actor.as_str());',
     'let writer = Some(p.actor.as_str());', 'group', 'a_second_vote_waits_on_those_yet_to_answer_it_not_on_who_answered_the_first'),
    ('group: a second vote waits on people before it opens', 'src/group/fold.rs', 'Some(since) if since <= self.at => Vote::Open {',
     'Some(since) => Vote::Open {', 'group', 'a_second_vote_waits_on_those_yet_to_answer_it_not_on_who_answered_the_first'),
    ('group: a second vote put to the house of the first', 'src/group/fold.rs', 'second = canon.holders_at(asked.1, since);',
     'second = canon.holders_at(asked.1, asked.2);', 'group', 'a_second_vote_after_turnover_asks_the_house_it_opened_to'),
    ('group: a command put forward by someone other than its lender', 'src/group/fold.rs', 'first_room(&held, a).map(Scope::as_str) != Some(super::COMMANDS) || !theirs',
     'first_room(&held, a).map(Scope::as_str) != Some(super::COMMANDS) || (false && !theirs)', 'group_commands', 'every_reader_case_answers_alike'),
    ('group: a command counted outside its room', 'src/group/fold.rs', 'first_room(&held, a).map(Scope::as_str) != Some(super::COMMANDS) || !theirs',
     '(false && first_room(&held, a).map(Scope::as_str) != Some(super::COMMANDS)) || !theirs', 'group_commands', 'every_reader_case_answers_alike'),
    ('group: an unreadable act of the rules leaves the approvals read', 'src/group/record.rs', '        } => entry(&r.id).is_some_and(act_kind),',
     '        } => false && entry(&r.id).is_some_and(act_kind),', 'group_commands', 'every_reader_case_answers_alike'),
    ('group: a settled proposal reopened by what is written after', 'src/group/fold.rs', 'for t in times.into_iter().filter(|t| filed <= *t && *t <= until) {',
     'for t in [until] {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a withdrawal is forgotten', 'src/group/fold.rs', 'Some(t) => find(t).map(|t| (t, Why::Withdrawn)).into_iter().collect(),',
     'Some(_) => Vec::new(),', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a procedure approves itself', 'src/group/fold.rs', 'let under = d.deciding(scope.as_ref(), a.ts_unix);',
     'let under = rule.clone();', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a back-dated filing cuts a notice period', 'src/group/fold.rs', '}) => (held.iter().filter(placing).map(|p| p.ts_unix)).fold(a.ts_unix, i64::max),',
     '}) => (held.iter().filter(placing).map(|p| p.ts_unix)).fold(a.ts_unix, i64::min),', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: a rule's author lifts it alone", 'src/group/fold.rs', '            && decider.open(&puts, &fates, t, filed)\n',
     '', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: arrival order changes a verdict', 'src/group/fold.rs', '        put.sort_by(|x, y| (x.ts_unix, &x.id).cmp(&(y.ts_unix, &y.id)));\n',
     '', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a change of procedure put by someone not in the group', 'src/group/fold.rs', 'if !holds(a, scope.as_ref(), a.ts_unix) {',
     'if false && !holds(a, scope.as_ref(), a.ts_unix) {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: an act canon doesn't verify said counted", 'src/group/fold.rs', '    took.extend(\n        unverified\n',
     '    took.extend(\n        Vec::<ActId>::new()\n', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: each entry said as the record reader read it, not as folded', 'src/group/fold.rs', 'state.entries = taken(&read.entries, &readings);',
     'state.entries = read.entries.clone();', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a setting outside the house read as one by someone not holding it', 'src/group/fold.rs', 'Some(NoEffect::OutsideHouse)\n',
     'Some(NoEffect::NotHolder)\n', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: a setting placed in another room than its words name read by its words', 'src/group/fold.rs', '        if at.is_empty() || agrees(x) {',
     '        if true || at.is_empty() || agrees(x) {', 'group_sweep', 'a_settings_room_is_its_words_and_its_authors_placement_alike'),
    ("group: one placed setting sets aside others' unplaced ones", 'src/group/fold.rs', '        if at.is_empty() || agrees(x) {',
     '        if (at.is_empty() && (p.scope.is_none() || !placed.iter().any(|y| agrees(y) && y.0.filed <= p.filed))) || agrees(x) {', 'group_sweep', 'a_settings_room_is_its_words_and_its_authors_placement_alike'),
    ('group: a placement written later moves a setting', 'src/group/fold.rs', '.filter(|s| s.ts_unix == a.ts_unix && s.actor == a.actor)',
     '.filter(|s| s.actor == a.actor)', 'group_sweep', 'a_settings_room_is_its_words_and_its_authors_placement_alike'),
    ("group: a writer's own waiting proposal withdrawn only by agreement, seen by canon's group reader", 'src/group/fold.rs', '            fates[i].agreed = Some(filed);\n            continue;\n',
     '', 'group_sweep', 'canon_s_group_reader_reads_each_room_as_the_fold_does_but_for_its_known_gaps'),
    ('group: whose yes could carry it ordered by act id in the second it is read', 'src/group/fold.rs', '                && who.contains(&a.actor.as_str())\n',
     '                && false\n', 'names', 'whose_yes_could_carry_it_is_the_same_whatever_people_are_called'),
    ('group: a room given by one member holding the house', 'src/group/fold.rs', 'Some(v) => v.holders_at(scope, t),',
     'Some(_) => canon.holders_at(scope, t),', 'rooms', 'a_room_is_given_by_the_houses_procedure_never_by_one_member'),
    ('group: a room with no procedure of its own given by one member', 'src/group/fold.rs', 'Some(v) => v.holders_at(scope, t),',
     'Some(_) => canon.holders_at(scope, t),', 'rooms', 'a_room_with_no_procedure_of_its_own_is_given_and_taken_back_by_the_houses'),
    ('group: who holds a room read without the procedure above it', 'src/group/fold.rs', '.filter(|r| !decider.lapsed(r, at.saturating_add(1)))',
     '.filter(|r| r.scope.is_some() && !decider.lapsed(r, at.saturating_add(1)))', 'rooms', 'a_room_is_taken_back_by_the_houses_procedure_never_by_one_member'),
    ('group: a room taken back keeps the procedure its holders had', 'src/group/fold.rs', 'back.is_some_and(|m| r.since <= m)',
     'false && back.is_some_and(|m| r.since <= m)', 'rooms', 'a_room_taken_back_is_decided_by_the_room_covering_it'),
    ('group: who holds each room left unsaid', 'src/group/fold.rs', 'rooms: rooms.changes(members, |a, filed| decider.stops(a, filed)),',
     'rooms: Vec::new(),', 'rooms', 'each_room_given_and_taken_back_is_said_with_when'),
    ('group: a room taken back said given', 'src/group/fold.rs', '(holder, scope, Change::TakenBack, None)',
     '(holder, scope, Change::Given, None)', 'rooms', 'each_room_given_and_taken_back_is_said_with_when'),
    ('group: a no after the refusal named in it', 'src/group/fold.rs', 'let stood = last_words(asked, acts, *at);',
     'let stood = last_words(asked, acts, i64::MAX);', 'rooms', 'a_refusal_names_only_the_nos_that_stood_when_it_was_made'),
    ('group: a refusal names a first word since changed', 'src/group/fold.rs', '.is_none_or(|(t, _)| *t <= a.ts_unix)\n',
     '.is_none()\n', 'rooms', 'a_refusal_names_only_the_nos_that_stood_when_it_was_made'),
    ('group: a room still waiting left unsaid', 'src/group/fold.rs', 'out.asked.push((a.clone(), d.filed))',
     '()', 'rooms', 'a_room_still_waiting_says_who_could_stop_it'),
    ('group: who could stop a waiting room left unsaid', 'src/group/fold.rs', 'stops: stops(a, *t),',
     'stops: None,', 'rooms', 'a_room_still_waiting_says_who_could_stop_it'),
    ('group: who could stop a room read from the room, not who decides it', 'src/group/fold.rs', 'canon.holders_at(Some(&by), filed);',
     'canon.holders_at(match &a.kind { ActKind::Grant { scope, .. } | ActKind::Withdraw { scope, .. } => Some(scope), _ => None }, filed);', 'rooms', 'a_room_still_waiting_says_who_could_stop_it'),
    ('group: a no that would stop a room read as a yes', 'src/group/fold.rs', 'true => Some((w, canon_core::Pull::Against)),',
     'true => Some((w, canon_core::Pull::Toward)),', 'rooms', 'a_room_still_waiting_says_who_could_stop_it'),
    ("group: a room's no that could stop it said as one already given", 'src/group/fold.rs', '(rest && undecided(w))',
     'rest', 'rooms', 'a_room_still_waiting_says_who_could_stop_it'),
    ('group: a no asked after with no reason', 'src/group/fold.rs', 'canon_core::Pull::Against => String::from("No."),',
     'canon_core::Pull::Against => String::new(),', 'rooms', 'who_could_stop_a_room_is_said_under_every_procedure'),
    ('group: a room that can no longer pass left unsaid', 'src/group/fold.rs', 'let cannot_pass = needs(&pool, fails).map(nos);',
     'let cannot_pass: Option<Nos> = None;', 'rooms', 'who_could_stop_a_room_is_said_under_every_procedure'),
    ('group: whether a room can pass judged before its wait ends', 'src/group/fold.rs', 'if rest { over } else { self.at }',
     'self.at', 'rooms', 'who_could_stop_a_room_is_said_under_every_procedure'),
    ('group: a join never read', 'src/group/fold.rs', '        ActKind::Grant { scope, .. } => Some(scope.clone()),',
     '        ActKind::Grant { scope, .. } if scope.as_str() != MEMBERS => Some(scope.clone()),', 'rooms', 'a_join_is_decided_by_the_houses_procedure_and_never_makes_a_member'),
    ('group: a join admitted made a member', 'src/group/fold.rs', '                        joined.extend(found.given);',
     '                        read.given.extend(found.given);', 'rooms', 'a_join_is_decided_by_the_houses_procedure_and_never_makes_a_member'),
    ('group: a join admitted left unsaid', 'src/group/fold.rs', '.chain(&self.joined)',
     '', 'rooms', 'a_join_is_decided_by_the_houses_procedure_and_never_makes_a_member'),
    ('group: a room turned down left unsaid', 'src/group/fold.rs', 'out.refused.push((a.clone(), reason));',
     'let _ = reason;', 'rooms', 'a_room_the_house_turns_down_is_said_with_why'),
    ('group: a room turned down said as of the reading, not its refusal', 'src/group/fold.rs', 'refusal(&(t, by),',
     'refusal(&(at, by),', 'rooms', 'a_room_the_house_turns_down_is_said_with_why'),
    ("group: a room's holder leaving the house left unsaid", 'src/group/fold.rs', '            if let Some(a) = left {',
     '            if let Some(a) = left.filter(|_| false) {', 'rooms', 'a_holder_who_leaves_the_house_is_said_to_hold_the_room_no_more'),
    ("group: a room's term end left unsaid", 'src/group/fold.rs', '} => (holder, scope, Change::Given, *horizon),',
     '} => (holder, scope, Change::Given, None),', 'rooms', 'a_room_given_for_a_term_says_when_it_ends'),
    ('group: sanctions: a sanction harder than its rung comes into force', 'src/group/fold.rs', 'if !rung.is_some_and(|r| r.allows(&s.step, since))',
     'if false && !rung.is_some_and(|r| r.allows(&s.step, since))', 'sanctions', 'dana_leaves_the_printer_hot'),
    ('group: sanctions: a sanction never lapses', 'src/group/fold.rs', 'let lapsed = live && until.is_some_and(|u| u <= at);',
     'let lapsed = false && until.is_some_and(|u| u <= at);', 'sanctions', 'dana_leaves_the_printer_hot'),
    ("group: sanctions: a sanction's end never read again", 'src/group/fold.rs', 'deadlines.extend(until.filter(|u| live && *u > at));',
     'let _ = live;', 'sanctions', 'dana_leaves_the_printer_hot'),
    ('group: sanctions: a repair resets no count', 'src/group/fold.rs', 'canon_core::ladder(prior.iter().map(|(_, c)| c), keyed, true)',
     'canon_core::ladder(prior.iter().map(|(_, c)| c), keyed, false)', 'sanctions', 'dana_leaves_the_printer_hot'),
    ('group: sanctions: a second decision on one breach climbs a rung', 'src/group/fold.rs', 'in_force(puts, fates, j, s.breach)',
     'in_force(puts, fates, j, since)', 'sanctions', 'a_second_decision_on_one_breach_is_no_harsher_than_the_first'),
    ('group: sanctions: a repair agreed after the breach resets its count', 'src/group/fold.rs', 'in_force(puts, fates, j, s.breach)',
     'in_force(puts, fates, j, if matches!(value(j), Some(Value::Repair(_))) { since } else { s.breach })', 'sanctions', 'a_repair_before_the_breach_resets_and_one_after_it_does_not'),
    ('group: sanctions: a sanction for a breach after it decided', 'src/group/fold.rs', '_ if later(p) => Some(NoEffect::BreachLater),',
     '_ if false && later(p) => Some(NoEffect::BreachLater),', 'sanctions', 'a_sanction_for_a_breach_after_it_is_words'),
    ('group: sanctions: a held sanction names nothing it counted', 'src/group/fold.rs', 'counted: counted.iter().map(|c| c.act.to_string()).collect(),',
     'counted: Vec::new(),', 'sanctions', 'dana_leaves_the_printer_hot'),
    ('group: sanctions: a reworded rule starts a new ladder', 'src/group/fold.rs', 'while let Some(id) = ids.get(i).cloned() {',
     'while let Some(id) = None::<ActId> {', 'sanctions', 'a_reworded_rule_keeps_its_ladder'),
    ('group: sanctions: a sanction on a guest key decided', 'src/group/fold.rs', '_ if stranger(p) => Some(NoEffect::NotMember),',
     '_ if false && stranger(p) => Some(NoEffect::NotMember),', 'sanctions', 'a_sanction_on_a_guest_key_is_words'),
    ('group: sanctions: no ladder read as any', 'src/group/fold.rs', 'fates[i].held = Some(Why::NoLadder);',
     '', 'sanctions', 'with_no_ladder_a_sanction_is_said_never_enforced'),
    # src/group/record.rs
    ('group: a record judged at an entry however far past the clock', 'src/group/record.rs', 'times.filter(|&t| t <= reach).fold(now, i64::max)',
     'times.fold(now, i64::max)', 'group', 'a_record_is_judged_at_its_newest_entry_within_reach_of_the_clock'),
    ('group: a record judged at the clock past its newest entry', 'src/group/record.rs', 'times.filter(|&t| t <= reach).fold(now, i64::max)',
     'times.filter(|&t| t <= reach).fold(now, |at, _| at)', 'group', 'a_record_is_judged_at_its_newest_entry_within_reach_of_the_clock'),
    ("record: a founder's say begins with the house, not when they began", 'src/group/record.rs', 'let span = (s.joined.unwrap_or(FOUNDED_AT), s.left);',
     'let span = (s.joined.unwrap_or(0), s.left);', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: a leaver keeps their say', 'src/group/record.rs', '        acts.extend(left);\n',
     '        drop(left);\n', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: an entry for a name two people had counted as the first's", 'src/group/record.rs', '(one, None) => Ok(one),',
     '(one, _) => Ok(one),', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: an entry dated before the house counted', 'src/group/record.rs', 'if e.ts_unix <= FOUNDED_AT {',
     'if false && e.ts_unix <= FOUNDED_AT {', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: refs this build can't read read as keyed", 'src/group/record.rs', 'Some(_) => return Err(Some(Uncounted::Unreadable)),',
     'Some(_) => Refs::Keyed,', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: an act speaking as someone else counted', 'src/group/record.rs', 'if (act.get("actor"))',
     'if false && (act.get("actor"))', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: a grant of the house's say counted", 'src/group/record.rs', 'if scope == room => {',
     'if false && scope == room => {', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: an undoing of membership counted', 'src/group/record.rs', 'if targets.iter().any(|t| ours.contains(t)) => {',
     'if false && targets.iter().any(|t| ours.contains(t)) => {', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: a position's older `about` not read", 'src/group/record.rs', '("position", &["about", "citing"]),',
     '("position", &["citing"]),', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: an unsure entry read as its first reading', 'src/group/record.rs', 'Some(acts) => Made::Unsure(acts, read, could),',
     'Some(acts) => Made::Line(Box::new(acts[0].clone()), read),', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: a correction not its writer's undoing", 'src/group/record.rs', 'let Some(by) = by.map(human).filter(|_| !targets.is_empty()) else {',
     'let Some(by) = by.map(human).filter(|_| false) else {', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: the simplest fork not told as its two readings', 'src/group/record.rs', 'let simple = forks == 1',
     'let simple = false && forks == 1', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: a forked act never absent', 'src/group/record.rs', 'unsure.push([r, vec![gone]].concat());',
     'unsure.push([r.clone(), vec![gone, r[0].clone()]].concat()[..1].to_vec());', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: an entry not following its writer's last not a gap", 'src/group/record.rs', 'RecordGap::SequenceHole { actor, .. } | RecordGap::WrongPrevious { actor, .. } => {',
     'RecordGap::SequenceHole { actor, .. } => {', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: a fork not said as whose', 'src/group/record.rs', '(None, Some(name)) => Whose::Forked(name),',
     '(None, Some(_)) => Whose::Nobody,', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: a carrier's `<part>/act` not read", 'src/group/record.rs', 'k == "act" || k.ends_with("/act")',
     'k == "act"', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: a page's own `act` not read", 'src/group/record.rs', 'k == "act" || k.ends_with("/act")',
     'k.ends_with("/act")', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: another app's entry read as House rules'", 'src/group/record.rs', 'p.get("app").and_then(Value::as_str) == Some(app)',
     'p.get("app").is_some() || app.is_empty()', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: an entry for a name counted for one who joined after it', 'src/group/record.rs', '        .filter(joined)\n',
     '        .filter(|s| joined(s) || true)\n', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ("record: a keyed entry's references read as older ids", 'src/group/record.rs', 'let fields = if e.refs == Refs::Named { refs(op) } else { &[] };',
     'let fields = refs(op);', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: an undoing of an earlier act from a fork dropped', 'src/group/record.rs', 'undoes.extend(u.into_iter().filter(earlier));',
     'undoes.extend(u.into_iter().filter(earlier).filter(|_| false));', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('record: a reference read again once all is read widened to its id as written', 'src/group/record.rs', 'if each.is_empty() {',
     'if each.is_empty() || self.made[i].is_some() {', 'group', 'a_groups_record_reads_as_svrngs_read_it'),
    ('group: an entry tied to no one key decides as whom it names', 'src/group/record.rs', 'Made::Line(a, _) if !kept[i].tied => {',
     'Made::Line(a, _) if false && !kept[i].tied => {', 'group_commands', 'every_reader_case_answers_alike'),
    ('group: an entry tied to no one key decides by being set aside', 'src/group/record.rs', 'Some(one) => Ok((one, false)),',
     'Some(_) => Err(Uncounted::NoKey),', 'group_commands', 'every_reader_case_answers_alike'),
    ('group: a leave and a rejoin in one second ordered by how keys sort', 'src/group/record.rs', 'Some((_, last)) if last.is_none_or(|l| from <= l) => {',
     'Some((_, last)) if last.is_none_or(|l| from < l) => {', 'group_commands', 'every_reader_case_answers_alike_with_keys_as_long_as_real_ones'),
    ('group: one person who joined again read as two of that name', 'src/group/record.rs', 'let keys: BTreeSet<&str> = spans',
     'let keys: Vec<&str> = spans', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ("group: an agent's position tallied as a voter of its own", 'src/group/record.rs', '        return Ok((k, true));',
     '        return Ok((&e.actor, true));', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    ('group: an unattributable entry decides', 'src/group/record.rs', 'Made::Line(a, _) if !kept[i].tied => {',
     'Made::Line(a, _) if false && !kept[i].tied => {', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    # src/lib.rs
    ('facts: an unreadable entry dropped', 'src/lib.rs', '    record.withholds(&mut facts.unknown);\n',
     '    record.withholds(&mut Vec::new());\n', 'group_commands', 'every_reader_case_reads_alike_by_facts_and_by_the_fold'),
    ('facts: a part missing that holds the house read whole', 'src/lib.rs', '    record.withholds(&mut facts.unknown);\n',
     '    record.withholds(&mut Vec::new());\n', 'group', 'every_group_vector_reads_alike_by_facts_and_by_the_fold'),
    ('group: the evidence leaves out what the reader withheld', 'src/group/fold.rs', '        (withheld, holds) => serde_json::to_vec(&(whole, withheld, holds)),',
     '        (_, _) => serde_json::to_vec(&whole),', 'group_commands', 'an_unreadable_rule_withholds_the_approvals_by_facts_as_by_the_fold'),
    # src/group/replay.rs
    ('group: a decision read by facts replayed by the fold', 'src/group/replay.rs', '    let facts = facts(kept.by, &kept.read, bytes, kept.at)?;',
     '    let facts = facts(By::Fold, &kept.read, bytes, kept.at)?;', 'group_sweep', 'a_kept_decision_replays_from_the_bytes_it_pins_and_from_nothing_else'),
    ('group: replay reads a record other than the head read', 'src/group/replay.rs', 'if pin(given) != r.sha256 {',
     'if false && pin(given) != r.sha256 {', 'group_sweep', 'a_kept_decision_replays_from_the_bytes_it_pins_and_from_nothing_else'),
    ('group: a kept command other than the one judged replays', 'src/group/replay.rs', 'if d.effect.fingerprint() != kept.decision.exercise_fingerprint {',
     'if false && d.effect.fingerprint() != kept.decision.exercise_fingerprint {', 'group_sweep', 'a_kept_decision_replays_from_the_bytes_it_pins_and_from_nothing_else'),
    ('group: a refusal replayed as permit', 'src/group/replay.rs', 'let replayed = (kept.decision)\n        .replay(&d.basis, &k::Evidence::default())\n        .map_err(Unreplayed::Kernel)?;',
     'let replayed = kept.decision.clone();', 'group_sweep', 'a_kept_decision_replays_from_the_bytes_it_pins_and_from_nothing_else'),
    ('group: a kept reason replayed unchecked', 'src/group/replay.rs', 'if let Some(group) = otherwise {',
     'if let Some(group) = otherwise.filter(|_| false) {', 'group_sweep', 'a_kept_decision_replays_from_the_bytes_it_pins_and_from_nothing_else'),
    # tests/sweep/model.rs
    ('group: the model holds a proposer a yes whatever they say after (by hand)', 'tests/sweep/model.rs', '(says.get(w).copied()).or_else(|| (*w == p.by).then_some(Say::Yes))',
     '((*w == p.by).then_some(Say::Yes)).or_else(|| says.get(w).copied())', 'group_sweep', 'each_person_counts_once_by_their_latest_word'),
    ('group: the model holds a proposer a yes whatever they say after (swept)', 'tests/sweep/model.rs', '(says.get(w).copied()).or_else(|| (*w == p.by).then_some(Say::Yes))',
     '((*w == p.by).then_some(Say::Yes)).or_else(|| says.get(w).copied())', 'group_sweep', 'the_door_answers_every_generated_history_as_the_plain_model_does'),
    # tests/promise.rs: two approvals in the same words, each standing in one reading or both
    ('promise: an approval one reading lacks lets her in', 'eudoxia:community/src/group/walk.rs',
     '.filter(|a| yeses.iter().all(|(b, ..)| b.contains(a)))', '.filter(|a| yeses.iter().any(|(b, ..)| b.contains(a)))',
     'promise', 'j_in_one_reading_and_k_in_the_other_warrant_nothing'),
    ('promise: an approval in every reading refused for the others beside it', 'eudoxia:community/src/group/walk.rs',
     '.filter(|a| yeses.iter().all(|(b, ..)| b.contains(a)))', '.filter(|_| yeses.iter().all(|(b, ..)| *b == by))',
     'promise', 'k_in_every_reading_lets_kim_in_on_k'),
    # tests/access_model.rs: the access model's comparisons, each setting written as Eudoxia spells it
    ('access model: a together never required', 'eudoxia:community/src/group/walk.rs', '.filter(|x| x.jobs.contains(&j.name))',
     '.filter(|_| false)', 'access_model', 'every_access_model_comparison_answers_as_the_model_does'),
    ('access model: a held job not named read as malformed', 'eudoxia:community/src/group/walk.rs', 'None => Err(Reason::NotActivated),',
     'None => Err(Reason::Malformed),', 'access_model', 'every_access_model_comparison_answers_as_the_model_does'),
]




def git(*args):
    """A git command's output, or None where git can't say (no origin/main, no such file at the base)."""
    run = subprocess.run(["git", *args], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return run.stdout.decode() if run.returncode == 0 else None


def eudoxia_sources(lock):
    """Each Eudoxia package's source line in a Cargo.lock: the rev its plants were witnessed against."""
    blocks = lock.split("[[package]]")
    return sorted(l for b in blocks if 'name = "eudoxia' in b for l in b.splitlines() if l.startswith("source = "))


def reached():
    """Each plant a change since origin/main can reach, with why; every plant where the base can't be read."""
    base = git("merge-base", "origin/main", "HEAD")
    if base is None:
        return [(c, "origin/main unknown, so every plant") for c in cases]
    base = base.strip()
    changed = set()
    for listing in [git("diff", "--name-only", base, "HEAD"), git("diff", "--name-only", "HEAD"),
                    git("ls-files", "--others", "--exclude-standard")]:
        if listing is None:
            return [(c, "git could not list the changes, so every plant") for c in cases]
        changed.update(listing.split())
    was = git("show", f"{base}:scripts/check_plants.py")
    try:
        tree = ast.parse(was or "")
        known = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], "id", "") == "cases")
    except (SyntaxError, ValueError, StopIteration):
        known = []
    lock = git("show", f"{base}:Cargo.lock")
    moved = lock is None or eudoxia_sources(lock) != eudoxia_sources((root / "Cargo.lock").read_text())
    picked = []
    for case in cases:
        site = case[1]
        if case not in known:
            picked.append((case, "new or changed plant"))
        elif site.startswith("eudoxia:"):
            if moved:
                picked.append((case, "Cargo.lock's Eudoxia source differs from origin/main's"))
        elif not (root / site).is_file():
            picked.append((case, f"site {site} not found"))
        elif site in changed:
            picked.append((case, f"{site} changed"))
    return picked


args = sys.argv[1:]
if "--all" in args:
    picked = [(c, "--all") for c in cases]
elif [a for a in args if a != "--list"]:
    fragment = next(a for a in args if a != "--list")
    picked = [(c, f"label holds {fragment!r}") for c in cases if fragment in c[0]]
    assert picked, "no plant named so"
else:
    picked = reached()
for case, why in picked:
    print(f"plant to run: {case[0]} ({why})", flush=True)
if not picked:
    print(f"0 plants touched since origin/main; --all runs all {len(cases)}", flush=True)
if not picked or "--list" in args:
    sys.exit(0)
cases = [case for case, _ in picked]


def eudoxia_tree():
    """The Eudoxia checkout cargo resolved for this crate: the repository holding eudoxia-community."""
    meta = subprocess.run(["cargo", "metadata", "--format-version", "1", "--offline"], cwd=root, check=True,
                          stdout=subprocess.PIPE).stdout
    found = [p["manifest_path"] for p in json.loads(meta)["packages"] if p["name"] == "eudoxia-community"]
    assert len(found) == 1, "eudoxia-community resolved once"
    return Path(found[0]).parent.parent


# One workdir at a fixed path, copied once: cargo keys a path crate by where it lives, so each plant rebuilds only what
# its edit reaches. Eudoxia's tree is copied beside it and patched in, so a plant in Eudoxia reaches this crate's tests.
eudoxia = eudoxia_tree()
work = root / "target/plant-work"
shutil.rmtree(work, ignore_errors=True)
(work / "octavia").mkdir(parents=True)
for name in ["Cargo.toml", "Cargo.lock", "rust-toolchain.toml"]:
    shutil.copy2(root / name, work / "octavia" / name)
for directory in ["src", "tests", "fixtures"]:
    shutil.copytree(root / directory, work / "octavia" / directory)
shutil.copytree(eudoxia, work / "eudoxia", ignore=shutil.ignore_patterns("target", ".git"))
(work / "octavia/.cargo").mkdir()
(work / "octavia/.cargo/config.toml").write_text(
    '[patch."https://github.com/alexsbryan/eudoxia"]\n'
    f'eudoxia = {{ path = "{work / "eudoxia"}" }}\n'
    f'eudoxia-community = {{ path = "{work / "eudoxia/community"}" }}\n'
)


def located(site):
    if site.startswith("eudoxia:"):
        return work / "eudoxia" / site.removeprefix("eudoxia:")
    return work / "octavia" / site


# Each site as copied: a plant left behind is caught against this, and the trees may change while the plants run.
pristine = {site: located(site).read_text() for site in {case[1] for case in cases}}


# No debuginfo: a verdict reads the test's result and panic site, never a backtrace. sccache refuses incremental builds.
env = dict(os.environ, CARGO_TARGET_DIR=str(root / "target/plants"), CARGO_INCREMENTAL="1", RUSTC_WRAPPER="",
           CARGO_PROFILE_DEV_DEBUG="0", CARGO_PROFILE_TEST_DEBUG="0")
for label, site, needle, replacement, suite, test in cases:
    path = located(site)
    text = path.read_text()
    assert text == pristine[site], (label, "an earlier plant was left in the shared workdir")
    assert text.count(needle) == 1, (label, "plant must have exactly one site")
    path.write_text(text.replace(needle, replacement, 1))
    try:
        run = subprocess.run(["cargo", "test", "--offline", "--test", suite, test, "--", "--exact"], cwd=work / "octavia",
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
    finally:
        path.write_text(text)
    output = run.stdout.decode(errors="replace")
    print(f"plant: {label}\n{output}", flush=True)
    witnessed = "test result: FAILED" in output and "0 passed; 1 failed" in output and "could not compile" not in output
    assert run.returncode != 0 and witnessed, (label, "did not witness behavioral failure")
shutil.rmtree(work, ignore_errors=True)
print(f"passed: {len(cases)} compiled behavioral fault plants detected; working tree never mutated")
