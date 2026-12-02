| key | value type (expressed as string) | supported by tlType | description |
| --- | --- | --- | --- |
| cycleTime | double (s) | static, actuated, delay\_based | default cycle duration (has no effect for static tls) |
| offset | double (s) | static, actuated, delay\_based | offset for cycle start relative to simulation start |
| coordinated | bool | static, actuated, delay\_based | whether time in cycle is computed relative to simulation time |
| max-gap | double (s) | actuated | detector time-out for abandoning phase |
| show-detectors | bool | actuated | show/hide detectors in view |
| inactive-threshold | double (s) | actuated | time-out for switching to an unserved phase when running with the default phase-skipping logic |