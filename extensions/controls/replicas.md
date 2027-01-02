# What changes between 25 and 26 µV?

This independent calculation is specific to the two simulated replicas C-3-2 and C-4-2, their recorded cold contacts and the first five simulated panel reports. It uses neither the search algorithm nor Fork's model evaluator. The absolute error on a **whole contrast** is 3 µV, including all three reset runs. One contrast counts as one purchase.

With the sixth report fixed at 6 µV, consider the seventh report in microvolts.

| Seventh report | Conclusion at the supplied cold contacts |
|---|---|
| Below −3 or above 32 | The reports contradict the assumed model and error bounds. |
| From −3 through about 19.428203 | Every compatible response meets 17 mV. |
| Above about 19.428203 through about 25.428203 | A pass and a violation are both possible. |
| Above about 25.428203 through 32 | Every compatible response violates the limit. |

**Use exact values at a boundary.** With $t=28136181/1254500$ µV, the two interior cutoffs are $t-3$ and $t+3$. Equality at 17 mV counts as a pass. A new report that contradicts the experiment contract calls for an investigation.

## Why just two unknowns matter

The first eleven commanded currents equal 25 mA on both profiles. Convolving that load with the supplied cold impulse response gives $v=8502463819/501800000$ mV at slot 11. The static response is linear over the load range of this example. The prefix before this slot is ten identical 25 mA holds.

Let $x$ and $y$ denote the two true contrasts at this prefix, in µV at a 10 mA read. In the workload slot the current is 2.5 times as large. The mean drop on the second replica is therefore $v+y/400$ mV. Solving $v+t/400=17$ gives the threshold above.

Each contrast is nonnegative. On each replica, the slot 12 prefix adds one more 25 mA hold. Its recorded 0 µV contrast bounds the ordered part by 3 µV there and at every earlier prefix. The residual allowance of 50 mΩ adds at most 500 µV. Hence $0 ≤ x,y ≤ 503$. The assumed 2 mΩ replica spread gives $|x-y| ≤ 20$.

The other slots cannot determine the peak. These are sufficient upper bounds at the same 10 mA read.

| Slots | True contrast ceiling | Reason |
|---|---:|---|
| 1 | 0 µV | Reset |
| 2 to 5 | 503 µV | Order bound from slot 12 plus residual |
| 6 to 10 | 29 µV | Five 6 µV readings plus error and transfer |
| 12 to 14 | 3 µV | Direct readings on both replicas |
| 15 | 46 µV | 22.560865 µV plus error and transfer, rounded up |
| 16 | Irrelevant | Zero commanded current |

Scaling each ceiling by its actual load current and adding its cold mean gives less than $v$ at every other slot. The checker verifies this with exact fractions.

## Why the feasible region has no missing points

There is an admissible construction for **every** pair in the square and diagonal band above. Express all terms as equivalent µV at a 10 mA read. Choose an ordered level $g$ of 3 if both $x$ and $y$ are at least 3, and zero otherwise. Then $x-g$ and $y-g$ are in $[0,500]$. When either contrast is below 3, the other is below 23 by the spread condition.

Use the stress state at retention 0.1, starting at zero, multiplying the old value by 0.1 and adding the positive part of current squared minus 100 at each step. A nondecreasing continuous law can ramp from zero at stress zero to $g$ at 300, stay at $g$ through 600, then ramp to 2,500 at 1,125 and stay there. All relevant active prefixes through slot 15 have stress in the plateau. The separate reference with fifteen 35 mA holds lies on the last plateau. This law obeys the order over the specified retention interval since it uses one of its retentions.

Set the total true contrasts on both replicas to 3 µV at the five shared reads and slots 12 to 14, and to 22.560865 µV at slot 15. Use $x$ and $y$ at slot 11. These assignments respect all earlier readings. Subtract $g$ to obtain the residual heights. The remaining histories can be realized by disjoint continuous bumps on the last fifteen currents, padded with zeros at the left. Choose a common radius smaller than half the minimum distance between distinct centers and smaller than the distance from each center to the in-band region. Each bump reaches its height at its own center and falls linearly to zero at that radius in the maximum norm. The same centers and shapes on the two replicas preserve the spread. The construction is causal and never needs the future load suffix.

## Crossing the measurement limits

For reports $a,b$ in µV, intersect the square and diagonal band with the two measurement intervals $[a-3,a+3]$ and $[b-3,b+3]$. The exact possible range on the second replica is

$$
[ \max(0,b-3,a-23), \min(503,b+3,a+23) ].
$$

Exchange $a,b$ for the first range. An empty range makes the two reports inconsistent. Otherwise the two lower endpoints are attainable together, as are the upper endpoints. Compare both intervals with $t$ to obtain the verdict. At $a=6$, a report of 25 still permits $y=22$, whereas 26 forces $y ≥ 23$.

## Run the comparison

From the repository root run `python3 -B -S -m extensions.controls.replicas`. Add `--sweep` for integer readings, reversed roles, saturation and consistency checks. The script builds the application from the checkout, obtains the supplied synthetic jobs and invokes the packaged command in a fresh temporary directory. It compares the exact lower and upper peaks, decision, bill and exit status. It imports no Fork modules. The reference inputs still come from Fork. This is a separate arithmetic check on a particular simulation, with no experimental validation.

The underlying OpenThread workload adaptations retain CC BY-SA 4.0. Attribution and terms appear in [the source notice](../order_margin/NOTICE.md). The independent checker is MIT licensed.
