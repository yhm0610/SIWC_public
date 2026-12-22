# First industrial workcell `line3_packcell_a`: how the IR encodes the rung descriptions

The industrial program is a packaging workcell. It has 10 modules: global run and fault control,
phase sequencing, assembly, two capping towers, vision, the robot arbiter, conveyor routing, final
handling and buffer storage. It has 152 rules.

Each rule has a text description (`title`, `guard`, `action`, `note`) and its encoding as read and
write tokens. The tokens follow the principles below. The text is the only basis for a token; no
detection or resolution result was used to choose one.

## Writes

| principle | text | token |
|:--|:--|:--|
| W1 | the rule clears, drops, releases, suppresses or consumes a named target | the target's variables are written 0 |
| W2 | global reset rule ("Global reset active", action "Clear ...") | every listed variable is written 0 |
| W3 | stage transition ("Move to / Enter / Proceed to / Advance to ...") | the stage that is left is written 0, the stage that is entered 1 |
| W4 | "Close <job>" | the job's stage, task and command variables are written 0; done and export flags stay 1 |
| W5 | the rule sets, seeds, latches, marks or starts a target | written 1 |

## Reads

| principle | text | token |
|:--|:--|:--|
| R1 | the guard states a condition negatively (no, not, without, off, cleared, not selected) | the read is 0 |
| R2 | the guard is a disjunction ("any", "or", "A/B") | one rule per alternative, named `<rung>_OR<k>`, all at the rung's position, with the same writes |
| R3 | a token names a condition the text does not mention | the read is not encoded |
| R4 | the text does not name a variable and its value cannot be read off it | the token is kept as written by the rung author |

## Safety stop

The safety stop `RB0021` ("Fence door open with worker in robot area") fires on the safety
devices only:
- the guard door is open (`I_SYS_GuardDoorClosed` = 0);
- a worker is in the robot area (`I_RB_WorkerInCell` = 1).

It does not depend on the run latch or on the robot busy state. It is the last rule in scan order
that writes the robot start command `O_RB_StartCycle`, and it writes it 0.

The safety requirement checked in the paper (R-safe):

> worker in cell and door open => `O_RB_StartCycle` = 0 at the end of the scan

## Safety-class annotation (`annotations/priority.json`)

Every rule has a class: safety (3), fault (2), production (1) or other (0). The class is taken from
the rule title and guard text, and the field `reason` quotes the text used. When the annotation
file is given to the resolution:
- a conflicting pair is won by the rule of higher class;
- between rules of equal class, the later rule in scan order wins.

Rules whose class could be read two ways are marked `"ambiguous": true` and carry an
`alternative_class`. Rules split into OR branches (`<rung>_OR<k>`) have the class of their rung.
