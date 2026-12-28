# Changelog

The library crates (`nt4-proto`, `nt4-core`, `nt4-derive`, `nt4`,
`nt4-wpimath`) share one version number. Pushing the tag `v<version>` publishes them; see "Releasing"
in README.md.

## 0.4.0 (2026-12-28)

Follows ntcore 2027.1 beta 1, whose new tests found server bugs that nt4
shared.

- A topic that got a deleted topic's id could be announced to a client
  before the old topic's `unannounce`, or replace its last value, when the
  two had different update periods. Messages for a reused id now stay in
  order (`OutgoingQueue::erase_id`).
- After a client's last subscription to a topic ended, messages still
  queued for it could wait until something flushed. They go out within the
  default 100 ms.
- When a topic is deleted, every client it was announced to gets the
  `unannounce`: publishers and former subscribers too, not only current
  subscribers. The server's own events are the same: a
  `ServerEvent::Unannounced` now also comes for a topic the server only
  published.
- A second `publish` with a pubuid already in use no longer creates (and
  announces) its topic, which then had no publisher and was never deleted.
- **Breaking**: the server's own code can't publish topics whose names start
  with `$` any more, as clients can't; they are the server's meta topics.
  `ServerCore::publish`, `Server::publish` and `Server::publish_generic`
  give a warning event instead, and setting the value does nothing (or
  returns `UnknownPublisher`). Entries with such names in a persistent file
  are skipped, with an error in `Server::persistent_load_errors`.
- The ported tests, the interop tests and the fuzzer's oracle now follow
  allwpilib v2027.1-1.0-beta and pyntcore 2027.1.0b1.

## 0.3.0 (2026-11-19)

Local values now follow ntcore's local storage, so a program sees the values
it writes. Found while building a dashboard: a toggle kept showing its old
state after it was clicked, because the server (rightly) doesn't send a
client's own values back.

- A value set through a publisher is the topic's value for that client at
  once: `Client::topic`, `Subscriber::get` and `ClientCore::value` show it,
  with or without a server, and across a reconnect. The same goes for the
  server's own publishers and subscribers. (Before, only values from the
  network were seen.)
- `Event::Value` and `ServerEvent::Value` have a new field, `local`: true for
  a value set by this client (or the server itself). Listeners now hear
  those writes too, as ntcore's value listeners do. **Breaking** for code
  that matches these variants without `..`.
- A value older than the topic's current one no longer replaces it (one
  that was on its way when we wrote ours, say); anything replaces a default
  (time 0), and a default only fills a topic with no value. The server still
  forwards older values to clients, as ntcore's does.
- Setting the value a topic already has sends nothing, as in ntcore. The
  new `PublishOptions::keep_duplicates` sends it anyway. **Breaking** for
  code that builds `PublishOptions` without `..Default::default()`.
- When the server answers our publish of a topic it already has, the topic
  keeps its value (it was cleared).
- On disconnect, or when a topic is unannounced, a `Subscriber` to a topic
  this client doesn't publish goes back to no value, as ntcore resets
  topics that no longer exist. Topics we publish keep theirs.
- The server's own `Subscriber` goes back to no value when a topic is
  deleted (its last publisher gone), as on a client.
- The server's clock no longer starts again at 0 when a `Server` starts: it
  starts from the wall-clock time (microseconds since the Unix epoch) and
  runs on the monotonic clock from there, so a restarted server carries on
  from where the last one stopped, as ntcore's does. Before, an ntcore
  client that reconnected to a restarted nt4 server resent its last values
  stamped with the old server's time, and every later value it sent looked
  older and was ignored: a dashboard couldn't change what it had written
  before the restart. `Server::now_us` values are large numbers now.
- New side-by-side conformance tests (`nt4/tests/conformance.rs`): each
  scenario runs on an ntcore server and ours, each with an ntcore client
  and ours, and everything must see what the all-ntcore run sees. They
  found the problems above; CI's interop job runs them.
- New `ClientCore::value` and `ClientCore::publishes`.

## 0.2.0 (2026-11-16)

- `#[derive(NtStruct)]`, in the new `nt4-derive` crate: turn on `nt4`'s
  `derive` feature and use `nt4::structs::NtStruct`. For a struct with
  named fields it builds the schema and the nested schemas from the field
  types, declared as wpimath's C++ schemas declare them, so they can't
  drift from the layout. A fieldless enum becomes a one-byte struct,
  `enum {A=0,B=1} int8 variant`, as WPILib's Java `StructGenerator` writes
  one. Options on the type: `#[nt4(name = "..")]`,
  `#[nt4(schema = "..")]`, `#[nt4(nested(A, ..))]` (the nested structs, in
  place of the fields', as `DifferentialSample` registers
  `HolonomicSample`) and `#[nt4(crate = "..")]`; on a field,
  `#[nt4(rename = "..")]` (its schema name, such as WPILib's camelCase
  `xWidth`).
- `StructField` has two new methods with defaults (not a breaking change):
  `schema_field(name)` gives a field's schema declaration (`double x`,
  `int16 raw[4]`, `Rotation2d angle`), and `for_each_field_schema` the
  schemas of the struct in a field. Using a type that isn't a
  `StructField` as a field now says so in the compiler error.
- `NtValue::properties()` (default: none) gives the properties a typed
  topic is published with; `publish` uses it.
- `nt4-wpimath`: new types `SwerveDriveKinematics<N>`
  (`struct:SwerveDriveKinematics__N`, the module positions, generic over
  the number of modules), `ChassisAccelerations`,
  `SwerveModuleAcceleration` (struct `SwerveModuleAccelerations`, as
  WPILib names it), differential and mecanum wheel positions, velocities
  and accelerations, `HolonomicSample` and `DifferentialSample`,
  `Rectangle2d` and `Ellipse2d`. The types are in modules by group
  (`geometry`, `kinematics`, `trajectory`, `shape`), re-exported at the
  crate root.
- `nt4-wpimath`'s types are built with the derive; the existing ones'
  schemas, sizes and nested schema order are unchanged. CI checks every
  type against WPILib's own struct definitions (C++, Java and RobotPy) at
  a pinned allwpilib commit, and a weekly job checks each newer allwpilib
  release. Types WPILib has that aren't here are listed, with reasons, in
  `scripts/schema_audit.txt`; the crate README says how to read or derive
  them, and how to ask for one.
- In the repository, not published yet: `nt4-photon`, PhotonVision
  pipeline results (`PhotonPipelineResult`, its targets, PnP and
  multi-tag results) as typed topics, in PhotonVision 2027's photonstruct
  format (hash `fd353b11...`). It will be published once PhotonVision 2027
  is released.

## 0.1.0 (2026-11-16)

First release.

- `nt4-proto`: NT 4.1 wire format. JSON control messages and MessagePack
  value frames, matching ntcore byte for byte; all of ntcore's
  `WireEncoderTest` and `WireDecoderTest` cases ported.
- `nt4-core`: sans-I/O `ClientCore` (announcements, publish and subscribe,
  time sync, keepalive, reconnect replay), `TimeSync`, and `OutgoingQueue`
  (port of ntcore's `NetworkOutgoingQueue`); ntcore's
  `NetworkOutgoingQueueTest` and the client cases of `TimeSyncTest` ported.
- `nt4`: tokio `Client` with typed `Publisher<T>` / `Subscriber<T>`,
  team-number server lookup, and interop tests against pyntcore 2027.0.0a8.
  `Client::events()` is lossless (an unbounded queue per reader, like
  ntcore's listener queues). `Client::topic` and `Client::topics` read the
  cached topics and values.
- Load benchmark against ntcore in `bench/` (see `bench/README.md`). Fixes
  it led to: queued messages go out as soon as time sync completes, the send
  tick is at most 100 ms, local publish and subscribe changes are sent at
  once, `TCP_NODELAY` is on, and `nt4-proto` decodes MessagePack directly
  (no rmpv at run time).
- Differential fuzzer in `crates/nt4-fuzz/` (see `crates/nt4-fuzz/README.md`).
  Generates structure-aware frames, runs nt4-proto and ntcore's own decoders
  on the same bytes, and compares. Found and fixed: invalid UTF-8 in string
  values was rejected (ntcore accepts them, using replacement characters);
  `-0` integer literals were parsed as `-0.0` (ntcore treats them as 0); JSON
  numbers are now parsed exactly (serde_json's `float_roundtrip`), as ntcore
  does; JSON nesting stops at 20 levels and the first of a repeated key wins,
  as in ntcore; a binary timestamp that doesn't fit in nanoseconds is
  rejected, as in ntcore. It also found an ntcore parser bug (a `null` member
  after a repeated key takes the repeated key's value), which nt4 does not
  copy.
- `nt4-wpimath`: WPILib's geometry and kinematics struct types, split out
  of `nt4` (where they were `nt4::wpimath`) so `nt4` stays a general
  NetworkTables library and the types can follow WPILib's yearly renames.
  `NtStruct::type_name()` and `schema()` are functions (they were the
  constants `TYPE_NAME` and `SCHEMA`), so generic struct types can be
  written.
- Publishing a value costs about half what it did (17 against 33 ns per
  value in a steady loop), and relaying one through the server about 40%
  less: no per-value copy of the topic name, value or encode buffer, no
  per-value target list on the server, and a cheaper hash for queue ids.
  `nt4_proto::encode_binary_parts` encodes a value message from borrowed
  parts.
- Receiving costs a quarter less CPU when frames are small and many, as on
  ntcore's unbatched localhost path (nt4-native 36.5% against 27.8% of a
  core at 157,000 frames/s, on a 2-core arm64 Linux VM; ntcore 23.2%).
  tungstenite now reads 8 KiB at a time instead of zero-filling 128 KiB
  before every read, and the client and server connection loops handle all
  frames already read under one lock, keep one timer per connection instead
  of one per frame, and flush only when they sent something.
- Two ordering bugs nt4 had copied from ntcore are fixed (found while
  raising test coverage; both in `docs/UPSTREAM_BUGS.md`): a client's
  `set_properties` right after `publish` could reach the server first and
  be ignored, when the publisher's period isn't the default; and a
  `flush()` within 5 ms of the previous send was dropped, so the value
  waited for its publisher's period.
- Minimum Rust version 1.85 (the first with edition 2024, and what the
  dependencies need), checked in CI.
- ntcore 2027 only: the interop tests, the fuzzer oracle and the benchmark
  use pyntcore 2027.0.0a8. ntcore 2026 behavior is not tracked.
