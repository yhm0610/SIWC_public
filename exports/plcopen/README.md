# PLCopen XML exports

Ladder programs of the article exported as PLCopen TC6 XML (graphical LD), for import into an IEC 61131-3
programming tool.

| file | program | rows | networks | coils | variables |
|:--|:--|--:|--:|--:|--:|
| `first_workcell_Q.xml` | first workcell, original program Q | 152 | 355 | 357 | 223 |
| `first_workcell_Qfinal.xml` | first workcell, final program Q' | 734 | 710 | 710 | 567 |
| `excerpt_StartCycle_Q.xml` | excerpt of Q: the networks whose coil is `O_RB_StartCycle` | 12 | 5 | 5 | 16 |
| `excerpt_StartCycle_Qfinal.xml` | excerpt of Q': the networks whose coil is `O_RB_StartCycle` | 12 | 4 | 4 | 22 |
| `public_water_control_water_control_Q.xml` | ESBMC-PLC `water_control`, original program Q | 6 | 2 | 2 | 7 |
| `public_water_control_water_control_Qfinal.xml` | ESBMC-PLC `water_control`, final program Q' | 6 | 3 | 3 | 7 |

- Every file exists in two schema versions: `<name>.xml` (namespace `tc6_0200`) and `<name>_tc6_0201.xml`
  (`tc6_0201`). The content is the same.
- `<name>_names.csv` maps each original variable name to the identifier used in the XML. Names that are not
  valid IEC 61131-3 identifiers are renamed.
- Each file holds one program `PLC_PRG` in LD. Every variable is a local `BOOL`; external inputs have an
  address `%IX`, external outputs `%QX`. In the excerpts every variable that the networks read is an input.

## Networks

- One network drives one coil of one variable.
- The rows of one rule group are the parallel branches of the network.
- The energise and de-energise rows of one coil form one plain coil.
- A row that writes an auxiliary in every scan is a plain coil.
- Every other network ends in a set coil (value 1) or a reset coil (value 0).
- A row that writes several variables is split per variable. Where the order of its coils matters, the row
  keeps one network with several coils, so a file can have more coils than networks.

## Import into CODESYS

Project -> Import -> PLCopenXML, select the `tc6_0200` file and replace the existing `PLC_PRG`.

Result in CODESYS V3.5 SP22 for the first workcell (`first_workcell_Q.xml`, `first_workcell_Qfinal.xml`):

| | Q | Q' |
|:--|--:|--:|
| compile errors | 0 | 0 |
| compile warnings (C0373: the address is not mapped to the device) | 82 | 82 |
| outputs marked by static analysis SA0004 (multiple write access on output) | 16 | 27 |
| write locations marked by SA0004 | 44 | 64 |

The programs were not run on a physical PLC.
