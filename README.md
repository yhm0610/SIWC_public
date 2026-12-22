# STA-SIWC data repository

Data for the article *Detection and Priority-Preserving Resolution of Scan-Induced Write Conflicts in PLC Ladder Logic with STA Decomposition* (submitted).

The repository contains:
- the intermediate representation (IR) of 112 of the 115 public programs and of the first industrial workcell;
- the detection and resolution outputs per program, including each final program Q';
- the result tables;
- the NuSMV models, properties and verdicts: equivalence of each final program with the original program (V4),
  the safety requirement of the first industrial workcell (V5), and the priority inversions of the first workcell;
- the first workcell, an excerpt of it and one public program exported as PLCopen XML ladder networks;
- a script that downloads the original public sources from their pinned origins and checks their hashes, and a
  script that re-runs NuSMV and compares the verdicts.

Not included:
- the analysis pipeline;
- the data of the second industrial workcell of the article, which are confidential;
- files derived from three public programs: two whose sources are under the GNU General Public License and one
  from a repository without a licence file (their sources and commits are listed below);
- the original benchmark source files (`scripts/fetch_thirdparty.py` downloads them);
- the programs with injected priority faults (edits of the first workcell; the article gives their results).

## Contents

```
inputs/
  industrial/            the first industrial workcell: rules.json, variables.json, annotations/priority.json,
                         PRINCIPLES.md (how the rung texts are encoded; safety-class annotation)
  benchmarks/<suite>/<program>/   IR of 112 of the 115 public programs: ESBMC-PLC 13, Rockwell 40 + 2 fixtures,
                         ESBMC-PLC-suite 54, Independent-OpenPLC 3
  sources.lock           origin, pinned commit / record, licence and SHA-256 of every original source file
outputs/
  tables/                result tables (CSV; map below)
  per_program/<program>[_annotations]/
                         detected_pairs.json, resolution.json, repaired_ir.json (the final program Q')
  figures_data/          the data behind the workcell figure
  case_startcycle.json   case study data (robot start command)
verification/
  <program>/*.smv        NuSMV models: V4 (Q x Q' induction and its negative control; Q x Q* for the public
                         programs), V5 models of the first workcell
  <program>/results.json verdict, engine and time per property
  line3_packcell_a/priority_inversions/
                         models of the priority inversions of the first workcell (reachability, group
                         requirements, controls), results.json, counterexamples.json
  manifest.json          all models with their properties and verdicts
  counterexamples.json   counterexample inputs of any false V4 verdict (empty when there is none)
  nusmv.json             NuSMV version and command lines
exports/
  plcopen/               PLCopen XML (graphical LD) of Q and Q': first workcell, StartCycle excerpt,
                         water_control; README.md
scripts/
  fetch_thirdparty.py    download the original sources and check their hashes
  check_nusmv.py         re-run NuSMV and compare with the stored verdicts
FORMAT.md                file formats, ternary encoding, auxiliaries, scan semantics D1-D6, tables
SMV_ENCODING.md          IR -> SMV translation with a worked example; properties and commands
LICENSES/<source>/       licence texts of the MIT and Apache-2.0 sources, copied unchanged from the pinned commit
```

Q is the original program, Q* its decomposition (files `*Q_decomp*`), and Q' the final program
(files `repaired_ir.json`, `*Qfinal*`).

## Map: article -> files

Items are named by their content.

| article item | file(s) | definitions |
|:--|:--|:--|
| scan semantics D1-D6 | - | `FORMAT.md` section 6 |
| detection and size: program size and detected conflicts before and after resolution | `outputs/tables/detect_summary.csv`, `detect_programs.csv`; `outputs/per_program/` | `FORMAT.md` sections 1-5, 7 |
| baseline: syntactic multiple-write checks compared with the detected SIWCs | `outputs/tables/baseline_multiple_write.csv` | `FORMAT.md` section 7 |
| layers: conflicting rung pairs by STA layer and the pairs that fired together | `outputs/tables/detect_layers.csv` | `FORMAT.md` sections 3, 7 |
| behaviour: scan-by-scan comparison of the final program with the original program | `outputs/tables/behaviour_summary.csv`, `behaviour_programs.csv`, `behaviour_exhaustive.csv`, `mismatch_by_correction.csv`, `priority_corrections.csv` | `FORMAT.md` section 7 |
| verification of the final programs | `outputs/tables/v4_programs.csv`, `v5_industrial.csv`, `safety_requirement.csv`; `verification/` | `SMV_ENCODING.md`, "Properties" and "Commands" |
| injection: priority faults injected into the first workcell | not included (the article gives the results) | - |
| time: processing time | `outputs/tables/timing_summary.csv`, `timing_programs.csv` | `FORMAT.md` section 7 |
| placement: exclusion in place compared with deferral | `outputs/tables/config_compare.csv` | `FORMAT.md` section 4 |
| priority inversions of the first workcell | `outputs/tables/priority_inversions.csv`, `priority_requirements.csv`, `priority_persistence.csv`; `verification/line3_packcell_a/priority_inversions/` | `SMV_ENCODING.md`, "Priority inversions of the first workcell"; `FORMAT.md` section 7 |
| CODESYS export | `exports/plcopen/` | `exports/plcopen/README.md` |
| representative case: robot start command | `outputs/case_startcycle.json`, `outputs/tables/safety_requirement.csv`, `verification/line3_packcell_a/V5_*.smv` | `SMV_ENCODING.md`, "Properties" |
| first industrial workcell (figure) | `outputs/figures_data/fig4_workcell_counts.csv` | - |

The columns `redundant_*` (same-value pairs) are data only: they are not discussed in the article.

## The final program

Every final program Q' is the compacted program. After resolution, (i) an auxiliary that no rule
reads is removed with its writing rows, and (ii) an auxiliary written by one unconditional row is
replaced in the guards that read it by that row's guard, when no variable of that guard is written
in between; the row is removed when no reader is left. Sizes are counted in rungs per target
variable, with rows (rule rows of the encoded program) alongside. `resolution.json` gives the
resolution trace (prevailing rule `winner`, overridden rule `loser`, priority corrections) and a block
`compaction` with the size and the re-detection result of Q'.

Detection includes a per-coil check: the set and reset rows of one coil whose guards never hold together under
the scan semantics are not conflicts. For the programs where it removes pairs, `resolution.json` lists them in
the block `per_coil_check`.

Equivalence (V4) of Q and Q' is checked by one-scan induction over every non-input variable
of Q (`V4_Q_x_Qfinal.smv`). On these free-start models every state is initial, so a true verdict at
BMC bound 0 means the property holds in every start state of one scan (field `meaning`).
`V4_Q_x_Qfinal_control.smv` is the negative control (one rule inverted; expected false). The
public `V4_Q_x_Q_decomp.smv` models compare the external outputs of Q and of the decomposed program Q*
from the all-zero state; a program without external output (the 42 Rockwell programs among them) gives
this product check no constraint, and for it the comparison of every non-input variable is the one to read.

## Programs and sources

Front-end: PLCopen XML (ESBMC-PLC, CONTROLLINO, ESBMC-PLC-suite, Independent-OpenPLC) and L5X (Rockwell)
ladder networks are translated rung by rung. Timers, counters and function-block outputs are free inputs.
In a network with several coils, the guards of one coil are split into disjoint terms. A coil whose guard
reads the coil itself, and whose set and reset rows would otherwise end differently from one evaluation of
the rung, reads a copy of the coil taken on entry to the rung (one program, `s15a_g_pump_alternation_g_pump_alternation`).

| source | folder | programs | licence | licence text | pinned origin |
|:--|:--|--:|:--|:--|:--|
| ESBMC-PLC benchmark suite | `ESBMC-PLC/` | 13 | CC-BY-4.0 | - | doi:10.5281/zenodo.20680071, file `esbmc-1.0.0-tacas2027.zip` |
| CONTROLLINO OpenPLC_examples | not included (licence) | 1 | no licence file (not redistributable) | - | GitHub CONTROLLINO-PLC/OpenPLC_examples @ 05b6c7b |
| L5Sharp test fixtures | `Rockwell/` | 19 | MIT | `LICENSES/L5Sharp/` | GitHub tnunnink/L5Sharp @ 8592fbf |
| hutcheb/acd sample resources | `Rockwell/` | 1 | Apache-2.0 | `LICENSES/acd/` | GitHub hutcheb/acd @ 019fb78 |
| LogixLibraries | `Rockwell/` | 22 | MIT | `LICENSES/LogixLibraries/` | GitHub JeremyMedders/LogixLibraries @ b27a0e7 |
| ESBMC-PLC benchmark suite, version 1.6.1 | `ESBMC-PLC-suite/` | 54 | CC-BY-4.0 (data), MIT (code) | - | doi:10.5281/zenodo.24702559, file `esbmc-plc-benchmark-suite-v1.6.1.zip`, SHA-256 `277341731ca6def0a173e1358a5feab30dceb7b33443ffbe1e34f3482d2e4403` |
| OPCUAUniCT/AAS-for-PLC (one OpenPLC program) | not included (licence) | 1 | GPL-3.0 | - | GitHub OPCUAUniCT/AAS-for-PLC @ dd42c50 |
| solarfiretech/Pallas (one OpenPLC program) | `Independent-OpenPLC/` | 1 | Apache-2.0 | `LICENSES/Pallas/` | GitHub solarfiretech/Pallas @ ead8f71 |
| omarfaruq-ai/Real-Time-Systems (one OpenPLC program) | not included (licence) | 1 | GPL-2.0 | - | GitHub omarfaruq-ai/Real-Time-Systems @ e0e0ca3 |
| sakunamary/Roaster_s7-200 (one OpenPLC program) | `Independent-OpenPLC/` | 1 | MIT | `LICENSES/Roaster_s7-200/` | GitHub sakunamary/Roaster_s7-200 @ 9eab83d |
| jjv432/SeniorDesign (one OpenPLC program) | `Independent-OpenPLC/` | 1 | MIT | `LICENSES/SeniorDesign/` | GitHub jjv432/SeniorDesign @ 519ab1e |

ESBMC-PLC-suite: 54 graphical ladder programs from 32 tasks (one or two variants per task); a textual variant
with a graphical twin is not counted again. The original source files are not included; the IR in
`inputs/benchmarks/` is derived from them (see `LICENSE`, section 3).

Three public programs are measured and counted in every table but no file derived from them (IR, per-program
outputs, NuSMV models) is included: two under the GNU GPL (`s15b_ind_press_safety_exercise5`, GPL-2.0, `s15b_ind_aas_mirror_mainprogram`, GPL-3.0) and one from a repository without a licence file
(`dimmer_light_control_dimmer`, CONTROLLINO OpenPLC_examples). Their sources, paths, commits and licences are
listed above and in `inputs/sources.lock`.

## Re-checking the model-checking results

Requirements: Python 3.9 or later (standard library only) and NuSMV 2.7.1
(https://nusmv.fbk.eu/). Point the environment variable `NUSMV` to the executable, or put
`NuSMV` on the `PATH`.

```
python scripts/check_nusmv.py                    # public V4, V5 and the priority inversions of the first workcell
python scripts/check_nusmv.py --industrial all   # also the V4 models of the first workcell and four BMC properties
```

Run time on the PC used to prepare this repository, with the two commands running at the same time: about 51 min for the first, about 51 min for the second. Each command runs one NuSMV process at a time.

The script prints one line per mismatch (and one line per model of the first workcell) and a final count.
Exit code 0 means every checked verdict equals the stored one.

## Fetching the original sources

```
python scripts/fetch_thirdparty.py --dest third_party
```

Each pinned archive is downloaded from GitHub or Zenodo, and every listed file is extracted and
checked against the SHA-256 in `inputs/sources.lock`. One source collection (CONTROLLINO
OpenPLC examples) has no licence file. It is listed with `"redistributable": false`; no file derived
from it is included, and the script does not download it. The first industrial workcell has no
external source: its IR in `inputs/industrial/` is the original.

## Citation

Please cite the article. To cite this repository, use `CITATION.cff`.

## License

The data (everything outside `scripts/`) is licensed under CC BY 4.0; the two scripts are licensed
under the MIT License. See `LICENSE`. The original benchmark sources keep their own licences
(`inputs/sources.lock`).
