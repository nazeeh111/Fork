# Can an unloaded reading qualify the next grip?

Two synthetic grippers both displace **32 µm after one second and 48 µm after two**. On the next grip one reaches **48.75 µm** and the other **64.155824 µm**. The requirement is at most **56 µm** at the end of that grip. The second grip is unavailable to the test selector.

Fork receives an input model for mechanical compliance through its existing rational response interface. A model restricted to fast relaxation certifies the limit. Including a possible slow liner overturns that conclusion. The cheapest sufficient test observes the gripper while it is unloaded.

## Check it

Run these commands at the repository root. Python 3.11 or later with its standard library suffices.

```sh
python3 -B -S -m extensions.controls.gripper --arithmetic
python3 -B -S -m extensions.controls.gripper --out work/grip
```

The first command checks the minimum price without invoking Fork. The second also reconstructs four certificates, passes them through the local [JSON interface](../../docs/engineering.md) and tests two invalid submissions. Use a fresh output directory or omit `--out` for a read-only replay. With NumPy and SciPy installed, `python3 -B -m extensions.controls.gripper --search --out work/new-grip` generates fresh proofs.

| Simulated device | Unloaded reading at slot 8 | Bound on the second grip | Simulated second grip |
|---|---:|---:|---:|
| Fast relaxation | 0.75 µm | 48.66482592 to 48.9 µm | 48.75 µm |
| Fast and slow relaxation | 16.155824 µm | 64.005824 to 64.305824 µm | 64.155824 µm |

The printed bounds above come from the saved certificates. On the second branch the fast-only family becomes inconsistent. The two cases were constructed to straddle the limit. The simulated second grip is withheld from inference, although the designers of the example knew both outcomes. This is a software test. No robot, sensor or independent lab was involved.

## What is being tested?

Apply 8 N for two one-second holds, release for four and apply 8 N for two more. The comparison trial omits the second application. Both start fully relaxed. A displacement reading after release can be purchased at slot 4, 6, 7 or 8. Each action uses a separate trial and costs the number of additional slots after the first two. The total budget is six. No change in clock, temperature or mechanical state is allowed between trials.

Use linear [Kelvin–Voigt creep](https://www.thphys.uni-heidelberg.de/~biophys/PDF/Skripte/Script_Continuum_Mechanics.pdf#page=13) in series, with no separate instantaneous or permanent displacement. A mode with compliance $k$ in µm/N and retention $r$ changes displacement from $z$ to $r z+(1-r)k F$ over one hold of force $F$. This is the solution for a spring in parallel with a viscous damper under constant force. One can choose any positive number of modes in each family or omit the family. Displacements add.

| Family | Retention per second | Maximum sum of compliances |
|---|---:|---:|
| Fast link | 0.05 through 0.60 | 10 µm/N |
| Slow liner | 0.75 through 0.93 | 21.5 µm/N |

The fast example has $(r,k)=(1/2,8)$. The slow example combines $(1/10,20/9)$ and $(9/10,20)$. The compiler in [gripper.py](gripper.py) expands the response into a polynomial for each schedule. The simulated observations use the state recurrence directly. The mechanical assumptions, bounds and costs are illustrative. The example makes no claim about a real gripper.

## Why the price is exactly six

The service requirement rules out a single report consistent with two outcomes on opposite sides of 56 µm **more than 1.5 µm apart**. An arbitrarily close pair can still prevent a decision near the limit.

**Upper bound.** Superposition makes the final displacement equal to the slot 2 reading in the first grip plus the unloaded slot 8 displacement, before accounting for instrument error. The identity holds for every retention, so no mode needs to be identified. The first two readings have absolute error at most 0.05 µm each. Each additional reading has error at most 0.10 µm. The sum used for prediction has error at most 0.15 µm, giving an interval of width 0.30 µm. Slot 8 costs six.

**Lower bound.** For retentions $a<1/2<b$, let $p=32(b-1/2)/(b-a)$. Use compliances $p/[8(1-a)]$ and $(32-p)/[8(1-b)]$. These give 32 and 48 exactly on the pilot. One passing model with $(a,b)=(0.05,0.778)$ gives 55.799028 µm on the second grip. For each cheaper test the table gives an alternative that can produce the same report as this passing model. All distances are in µm. The displayed readings are rounded.

| Slot | Cost | Alternative retentions | Possible shared report | Alternative second grip |
|---:|---:|---|---:|---:|
| 4 | 2 | 0.247 and 0.93 | 21.319418 | 62.807173 |
| 6 | 4 | 0.34 and 0.93 | 12.915671 | 58.884376 |
| 7 | 5 | 0.37 and 0.93 | 10.116038 | 57.362360 |

The arithmetic check verifies each compliance cap, the pilot, the overlapping reading intervals and each gap using fractions. It checks the upper identity coefficient by coefficient. The cheapest two distinct tests already cost six. At a lower budget a policy cannot switch to another test after seeing its first report. Repeating the same test would not remove the ambiguity under bounded errors. Thus even an adaptive policy with a worst-case guarantee needs six.

The [stored proof records](gripper.json) omit the generated job inputs. The script reconstructs them before calling the checker. To adapt this example, use `spec()` as an input template, change the constitutive law and make a new search. These numerical checks and the explicit lower bound refer only to the fixture above.

## Also check the electrical example

The [replica calculation](replicas.md) derives the exact decisions for two electrical loads from intervals in the plane. Run `python3 -B -S -m extensions.controls.replicas` to build a temporary executable and compare it with the formula. Add `--sweep` to exercise 117 cases including equality, inconsistent readings, saturation and reversed replica roles. Both checks are local and operate only on synthetic inputs.
