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
//!
//! Status: design, not yet code.
