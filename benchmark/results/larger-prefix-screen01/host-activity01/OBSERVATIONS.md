# Late host-activity observations

These are additional observations made by root during the completed larger-prefix campaign. They are not part of the frozen native launcher, continuous telemetry, or a retrospective idle-machine certificate.

The controller ran from 2026-10-17 02:55:42 UTC through 04:10:25 UTC. Its process ownership, resource bounds and result validation passed. It serialized this investigation's own native children; it did not exclude work belonging to other sessions or operating-system services.

Read-only `/usr/sbin/sysctl -n vm.loadavg` calls returned:

| Following UTC clock observation | 1-minute load | 5-minute load | 15-minute load |
|---|---:|---:|---:|
| 04:08:05 | 11.36 | 16.91 | 38.06 |
| 04:09:01 | 11.73 | 16.17 | 36.47 |

A contemporaneous `ps` snapshot showed the owned diagnostic at about one CPU core and several other active processes, including another Python process and macOS services. Load averages are not instantaneous CPU utilization, cache counters, or per-core residency. These snapshots establish that a quiet host was not verified; they do not establish the cause of an individual timing difference or the state throughout earlier runs.

The same G2 hierarchy input at 4,194,304 vertices had wall-time medians of approximately 8.496 seconds in descending order and 12.254 seconds in ascending order. That observed order/history difference remains in the completed tables. It is not removed as an outlier or attributed specifically to background work, caches, frequency, thermal state, or core placement.

The separately located six PerfAtlas CSR recordings occurred on October 16 at 22:54:05–22:57:25 UTC, before this campaign. Their known overlap was with the earlier prefix counter-only full-work capture, whose clocks were excluded from performance claims. This does not rule out other external activity during the current campaign.

The thirteen-size Google extension has not been released. Future timing work needs explicit host-activity observations and a declared guard; a passing guard will still not prove perfect execution-state equality.

Additional read-only power queries at 04:14 UTC returned no user-space sleep assertions and errors retrieving thermal/performance warnings. An arm64 `caffeinate -ims -t 43200` attempt exited 1 with `Failed to create PreventUserIdleSystemSleep assertion`. No keep-awake or thermal-state guarantee is claimed.
