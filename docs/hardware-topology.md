# Hardware topology API v1

`hardware.op` uses the existing authenticated Agent command channel. Board identity is detected
from the actual DT by the device; a client cannot select or override it. `manual` denotes pending
acceptance, not manual identity selection. Unknown/conflicting/unreadable identity refuses new wiring.

- `status` / `catalog`: return `hardware.board`, the installed HAT catalog, logical topology, revision, resolved
  routes, binding errors and pending-operation status. This is read-only and never exports PWM.
- `preview`, `request={topology, fan?, electrical_confirmed?}`: validate against
  `schemas/hardware-topology.schema.json` and current resources. `fan` is only needed for a new
  instance: name, boolean active_low, integer period_ns (1000..10000000), pulses_per_rev (1..16).
  Binding requires electrical_confirmed=true. Return a plan and one-use token valid for 120s.
- `apply`, `token`, `confirm=true`: recompute identity/config/inventory and refuse stale tokens.
  Back up topology and journal the cross-service operation. Newly created fans remain disabled.
  Existing fans can only be associated without hardware parameter changes. Removing an active
  binding is refused. Returns outputs_enabled=false (this operation enables no new outputs;
  previously running, identically-associated fans are not stopped).
- `save_draft`, `request`: save a non-executable draft, including on unknown boards.
- `pwm_preview` / `pwm_apply` / `pwm_rollback` resolve the binding selected by `device_id` in
  the supplied or applied topology. The connector's profile and the detected board determine the PWM pin.
  Apply forwards the setup preview token and confirm=true to the
  existing restricted helper. The response retains that helper's `preview` / `result` envelope.
  No automatic reboot; active overlays cannot be rolled back online.
- `reconcile`: read service inventory after an ambiguous write. Clears the journal only if commit
  is already recorded or all candidate-created instances are absent; otherwise preserve evidence.
  It never replays a write. Residual disabled, unbound fans may be removed explicitly in the fan UI.
- `speaker_status` reads the driver selected for the applied board/HAT wiring.
  `available` indicates whether the output controls can be accessed. The driver
  returns `can_test` and can explain a blocked test in `reason`. The D1 driver
  also reports the optional `line_balanced` mixer diagnostic and returns a null
  volume if the channels disagree.
  For routes with a deployment recipe, the image service reads the applied HAT
  mount and prepares that route. It tracks the board and speaker route together.
  While playback is unavailable, the optional `speaker.deployment` field reports
  `queued`, `preparing`, `reboot_required` or `error`. The operator controls the reboot.
- `speaker_retry`: requests another setup attempt for the applied D1 after a deployment
  error. Takes no parameters and returns the speaker state.
- `speaker_volume`: accepts integer `volume` from 0 through 100. Zero mutes the output and
  retains the prior volume. Positive values set PCM gain and preserve the mute state.
- `speaker_mute`: accepts boolean `muted` and controls the Line output switch. Both mixer
  writes return readback. These operations adjust runtime ALSA state.
- `speaker_test`: plays a 1.36-second stereo chime through the AIC3104 using the current mixer
  state. Three ascending notes ramp from 8% to 20% of PCM full scale. Both channels carry the
  same signal so the D1 right-channel speaker terminal receives each note. `test_played` reports
  successful PCM playback; audible output requires confirmation at the robot.

Studio's test tone, music skills and device TTS use the selected output. An unavailable
mounted speaker reports an error. The fan connector bindings are validated separately.
With no speaker mounted, music and TTS retain the system's default output.

Important errors: denied, invalid_topology, not_ready, mapping_mismatch, resource_busy,
stale_revision, outcome_unknown, unavailable. Existing service errors retain their service code.
No operation enables a robot policy, changes UART, writes servo EEPROM or performs motion.
`hat-profile.schema.json`, `hardware-topology.schema.json` and `hardware-api.schema.json`
define catalog, logical input and command/state envelopes. The topology schema rejects board_id
in client input; saved server metadata is not a client request. `fan.topology_blocked` reports
restart validation failures without changing the desired inventory or claiming physical power-off.
Logical topology is independent of Linux PWM/GPIO numbering. Fan inventory remains the sole
parameter truth and fanctl remains the sole PWM owner. Existing direct configurations are not
auto-associated. Version 1 supports a standard 40-pin header connection.

From protocol 1.12, a topology carries the installed HAT's `profile_id` and the connector key from
that profile. Connector names can differ across profiles. A binding requires the declared
`fan-pwm-with-optional-tach` usage and matching host capabilities. The catalog may also describe
I²C and GPIO pairs for display. The D1 profile still validates its revision-specific connector
set, schematic pin numbers, supply voltage and codec declaration.

D1 profile revision 4 adds a fan use to the J6 GPIO pair. A dual-use connector's
`fan_signals` maps PWM and tach to its named IO signals. On D1 these roles are
`io1` (J6.3) and `io2` (J6.4). A board can map two header pins to one PWM
channel by declaring `pwm_channel_of` on the alternate pin. Such ports cannot
be bound simultaneously. Older D1 profiles retain their original J6 GPIO use.

A HAT profile can supply `fan_ports_by_board` for the Studio fan selector. Each
board ID maps connector names to wiring notes. For a matching board, Studio offers
the listed connectors that support fan PWM on that board and displays the selected
connector's note. Boards without an entry use the existing catalog behavior.
D1 revision 5 lists J6 and J7 for Orange Pi Zero 3W.

The optional `speaker` describes the HAT's codec, output and physical wiring.
The image matches the detected board ID, mounted HAT profile ID and speaker
description to an installed driver and deployment recipe. Applying a display
name or editing a fan binding does not change the speaker selection.
