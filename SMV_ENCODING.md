# How an IR program becomes a NuSMV model

Each `.smv` file in `verification/<program>/` is generated from the IR by one translation, so that
one transition of the model is one PLC scan under the scan semantics D1-D6 (`FORMAT.md`, section 6).

## Translation

- Every variable is a `boolean`.
- External inputs are free `VAR`s without an assignment: they may take any value in every state,
  including the initial one. In a product model (V4) the input variables of both programs are
  joined by name, so both programs read the same inputs.
- Every other variable `v` has `init(v)` = its initial value (0 unless stated otherwise) and
  `next(v)` = its value at the end of the scan.
- The rules are translated in scan order as a chain of `DEFINE`s.
  - `<p>_g<pos>` is the guard of the rule at scan position `pos`. It is evaluated over the
    current value of each variable, i.e. after all earlier writes of the same scan (D1, D2).
  - A rule that writes 1 to `v` (SET) defines `<p>_x<pos>_<v> := g | <current v>`.
  - A rule that writes 0 (RESET) defines `<p>_x<pos>_<v> := !g & <current v>`.
  - A decomposition or resolution auxiliary (OTE marker, D4) takes the guard value itself.
- The last definition of a variable is its end-of-scan value. `next(v)` points to it.
- `<p>_g<pos>` therefore also means "the rule fired in this scan". The properties use it.

## Example (ESBMC-PLC `water_control`)

IR (5 rules, scan order):

| rule | reads | writes |
|:--|:--|:--|
| WaterControl0001P0 | Automatic_Manual_Switch=1, Pool_Low_Level_Sensor=1, Tank_High_Level_Sensor=0, Tank_Low_Level_Sensor=0 | Water_Pump:=1 |
| WaterControl0001P1 | Pool_Low_Level_Sensor=1, Start_Button=1, Tank_High_Level_Sensor=0 | Water_Pump:=1 |
| WaterControl0002P0 | Pool_Low_Level_Sensor=0 | Water_Pump:=0 |
| WaterControl0002P1 | Stop_Button=1 | Water_Pump:=0 |
| WaterControl0002P2 | Tank_High_Level_Sensor=1 | Water_Pump:=0 |

SMV (generated; the V4 product of Q and its decomposition Q* (files Q_decomp). Variables of Q have the prefix
`q_`, variables of Q_decomp the prefix `p_`; both read the same inputs `in_*`):

```smv
MODULE main
VAR
  in_0 : boolean; -- I_WaterControl_Automatic_Manual_Switch
  in_1 : boolean; -- I_WaterControl_Pool_Low_Level_Sensor
  in_2 : boolean; -- I_WaterControl_Start_Button
  in_3 : boolean; -- I_WaterControl_Stop_Button
  in_4 : boolean; -- I_WaterControl_Tank_High_Level_Sensor
  in_5 : boolean; -- I_WaterControl_Tank_Low_Level_Sensor
  q_v6 : boolean; -- O_WaterControl_Water_Pump
  p_v6 : boolean; -- O_WaterControl_Water_Pump
  p_v7 : boolean; -- M_NORM_AUX_0001
  p_v8 : boolean; -- M_NORM_AUX_0002
  p_v9 : boolean; -- M_NORM_AUX_0003
  p_v10 : boolean; -- M_NORM_AUX_0004
  p_v11 : boolean; -- M_NORM_AUX_0005
DEFINE
  q_g0 := in_0 & in_1 & !in_4 & !in_5; -- WaterControl0001P0
  q_x0_6 := q_g0 | q_v6;
  q_g1 := in_1 & in_2 & !in_4; -- WaterControl0001P1
  q_x1_6 := q_g1 | q_x0_6;
  q_g2 := !in_1; -- WaterControl0002P0
  q_x2_6 := !q_g2 & q_x1_6;
  q_g3 := in_3; -- WaterControl0002P1
  q_x3_6 := !q_g3 & q_x2_6;
  q_g4 := in_4; -- WaterControl0002P2
  q_x4_6 := !q_g4 & q_x3_6;
  p_g0 := in_0 & in_1 & !in_4 & !in_5; -- WaterControl0001P0__EE1
  p_g1 := p_g0; -- WaterControl0001P0__EE2
  p_x1_6 := p_g1 | p_v6;
  p_g2 := in_1 & in_2 & !in_4; -- WaterControl0001P1__EE1
  p_g3 := p_g2; -- WaterControl0001P1__EE2
  p_x3_6 := p_g3 | p_x1_6;
  p_g4 := !in_1; -- WaterControl0002P0__EE1
  p_g5 := p_g4; -- WaterControl0002P0__EE2
  p_x5_6 := !p_g5 & p_x3_6;
  p_g6 := in_3; -- WaterControl0002P1__EE1
  p_g7 := p_g6; -- WaterControl0002P1__EE2
  p_x7_6 := !p_g7 & p_x5_6;
  p_g8 := in_4; -- WaterControl0002P2__EE1
  p_g9 := p_g8; -- WaterControl0002P2__EE2
  p_x9_6 := !p_g9 & p_x7_6;
ASSIGN
  init(q_v6) := FALSE;
  next(q_v6) := q_x4_6;
  init(p_v6) := FALSE;
  next(p_v6) := p_x9_6;
  init(p_v7) := FALSE;
  next(p_v7) := p_g0;
  init(p_v8) := FALSE;
  next(p_v8) := p_g2;
  init(p_v9) := FALSE;
  next(p_v9) := p_g4;
  init(p_v10) := FALSE;
  next(p_v10) := p_g6;
  init(p_v11) := FALSE;
  next(p_v11) := p_g8;
INVARSPEC NAME V4 := (q_x4_6 <-> p_x9_6)
```

`q_x4_6` and `p_x9_6` are the values of the output `Water_Pump` at the end of the scan in the two
programs. `V4` is true when they are equal after every scan from every reachable state.

## Properties

| | model | property | reading |
|:--|:--|:--|:--|
| V4 | Q x Q_decomp (public programs) | external outputs equal at the end of every scan, same inputs, all-zero initial state | true = equivalent under D6; constrains nothing for a program without external outputs (the 42 Rockwell programs) |
| V4 | Q x Q' (`V4_Q_x_Qfinal.smv`) | one-scan induction IND: every state variable free at scan start; if every non-input variable of Q has the same value in Q and Q' at scan start, it has the same value at scan end | true at BMC bound 0 (every state is initial) = IND holds in every start state, so Q and Q' agree in every scan from equal initial states |
| V5 | industrial Q, Q', Q'+annotations | `(worker & !door) -> !StartCycle_end` | true = the safety requirement R-safe holds |

V5 is checked from two initial states:
- all variables 0;
- the production preset: `M_G_PLC_Run`, `M_G_CycleActive`, `M_G_SafeToRun`,
  `M_G_InterlockOK`, `M_P_Phase_ASSEMBLY`, `M_P_AnyPhaseValid`, `M_AS_Seq_RequestRobotPlace`,
  `M_AS_RequestService`, `M_RB_Req_AS_PLACE`, `M_RB_Grant_AS_PLACE`, `M_RB_Busy` = 1, the rest 0.

V4 of Q x Q_decomp starts from the all-zero state. V4 of Q x Q' has no initial-state constraint (every state is initial). Its negative control `V4_Q_x_Qfinal_control.smv` swaps set and reset of one non-auxiliary rule of Q'; it is expected false.

## Commands (NuSMV 2.7.1)

- Every property is run on its own, with BDD-based invariant checking:
  ```
  NuSMV -dynamic -coi -n <i> <file>
  ```
  The limit is 600 s for a public program and for the industrial V5 models, and 3,600 s for the
  two industrial V4 models.
- On a timeout the property is run with SAT-based bounded model checking (Een-Sorensson
  induction, which can also prove the property):
  ```
  NuSMV -source <script> <file>
  ```
  where `<script>` contains:
  ```
  go_bmc
  check_invar_bmc -a een-sorensson -k <k> -n <i>
  quit
  ```
  with k = 30 (and k = 50 for the industrial V4 models when time is left). A BMC result without
  a counterexample is reported as "no counterexample up to k". It is not a proof.

The V4 models of Q x Q' are run with the BMC script at k = 0 only.

`verification/<program>/results.json` lists, for every file and property, the verdict, the engine
(BDD or BMC) and the time. `verification/counterexamples.json` holds the inputs of any counterexample (none when every V4 is true).
`scripts/check_nusmv.py` re-runs the checks and compares the verdicts.

## Priority inversions of the first workcell

Files: `verification/line3_packcell_a/priority_inversions/`. In 10 conflicting pairs of the first workcell the
safety-class annotation changes the prevailing rule; in each, the rule of the lower class comes later in Q
(`outputs/tables/priority_inversions.csv`). The pairs form four groups (G1-G4). From the two initial states of V5,
with every input free in every scan, the models ask whether a scan is reachable in which both rules of a pair
fire and a contested variable ends with the value written by the lower-class rule.

- Models of Q (`*_Q_*.smv`) hold one program with prefix `p`. A rule fires in a scan when its guard `p_g<pos>` holds.
- Models of Q' (`*_Qfinal_*.smv`: without annotation; `*_Qfinal_annotations_*.smv`: with annotation) hold Q'
  (prefix `p`) and a stateless copy of Q (prefix `c`) that reads the variables of Q' at scan start. A rule of Q
  fires in a scan of Q' when its copy guard `c_g<pos>` holds: the guard computed from the scan's start values in
  the order of Q. (In Q' the two rows of a resolved pair cannot fire in the same scan.)
  `copy_check_Q_*.smv` checks on Q that the copy and the program agree (property `COPY`: every `c_g<pos>`
  equals `p_g<pos>`).
- The rule CV0011 has three rows (`CV0011_OR1`-`CV0011_OR3`); it fires when one of them fires.
- End-of-scan values are those of the program with prefix `p`.

| property | files | holds when |
|:--|:--|:--|
| `B<k>` | `reach_*` | no reachable scan in which both rules of pair k fire and a contested variable ends with the lower-class rule's value |
| `B<k>_v<j>` | `reach_*` | the same, for the j-th contested variable of a pair with two |
| `RG<g>` | `requirements_*` | the requirement of group g (`outputs/tables/priority_requirements.csv`), written from the rule titles |
| `NG<g>_<i>` | `requirements_*` | negated control: conjunct i of `RG<g>` with its conclusion negated; expected false, which shows that its antecedent is reachable |
| `COPY` | `copy_check_*` | see above |

`reach_Qswap<k>_*.smv` is the negative control of pair k: Q with the lower-class rule moved right before the
first row of the higher-class rule (for CV0011, before `CV0011_OR1`); it holds the properties of pair k only.

Commands: as above (BDD, 600 s; on a timeout BMC with Een-Sorensson induction, k = 30). Four properties
exceeded 600 s with BDD and were decided by BMC (field `bdd` in `results.json`); `scripts/check_nusmv.py` runs
them only with `--industrial all`. Every false verdict was confirmed by replaying its inputs under the scan
semantics. `counterexamples.json` gives, for each reachable pair, the shortest counterexample of Q: the initial
state and, for each scan, the inputs that are 1.
