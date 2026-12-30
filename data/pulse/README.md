# One cell under pulse loads

Phillip Kollmeyer (2018), [Panasonic 18650PF Li-ion Battery Data, Mendeley Data, V1](https://doi.org/10.17632/wykht8y7tg.1), licensed [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Measurements at the University of Wisconsin–Madison. The author and university have not endorsed Fork.

This subset contains all five multi-rate HPPC discharge MAT logs from [a public mirror](https://github.com/fededc88/Panasonic-18650PF-Data/tree/6d720489c9b5b95624e448d44e8e2c0e48bdacaf) and its test description. [The index](index.json) records exact URLs, original names and byte hashes. Files were renamed and otherwise left unchanged. We checked mirror blob identity at download. We have not independently compared the mirror byte-for-byte with the original deposited ZIP.

The study identifies contiguous discharge segments, rounds terminal readings to microvolts and selects a few rows, without inferring state of charge. It changes the data representation and defines an illustrative verification task. Derived records in `results/pulse` are attributed to the same source and shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code is separately licensed under MIT. Do not infer instrument accuracy from the number of digits, or a population of independent cells from the row count.

The archive came from one cell, through multiple temperatures in sequence. Prior discharge, aging, nonuniform sampling and the interrupted load pulses matter. The end voltage is a pre-existing recorded value. No prediction can change the original experiment.
