# Time-series workshop, anomaly discovery: from normal operation to a fault alarm

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/archetypeai/archetypeai-workshops/blob/main/timeseries_workshops/anomaly_discovery/anomaly_discovery_workshop.ipynb)

Starting from CSV files of a chemical plant's sensors, you use Newton's Anomaly Discovery agent, which is shown recordings of normal operation only, to produce:

1. a plot of the plant in normal operation and during a fault, cut into windows (short, equal-length slices of the recording),
2. a detector written by hand, to have something to compare the agent with,
3. an agent fitted on the platform to the recordings of normal operation,
4. a live anomaly score: one window of readings goes in, a score and a label (`normal` or `anomaly`) come back,
5. a table of 20 kinds of fault: which ones the agent catches, how soon, and which ones it cannot see.

| File | Use |
|---|---|
| `anomaly_discovery_workshop.ipynb` | the workshop: run the cells in order and write the five exercises |
| `SOLUTIONS_anomaly_discovery_workshop.ipynb` | the same notebook with every cell filled in |
| `SOLUTIONS_anomaly_discovery_workshop_executed.ipynb` | the solution as run end to end, with the plots, the fit's scores and the table of faults shown; read it on GitHub or download it to see the results without an API key |

## Running it

**Google Colab.** Click the badge above, or open https://colab.research.google.com/#create=true&upload=true and upload `anomaly_discovery_workshop.ipynb` (the same dialog is File → Upload notebook inside Colab). Paste your API key into the setup cell (section 1).

**Locally.** Python 3.10 or later: `pip install "archetypeai>=26.11.11" numpy pandas matplotlib jupyter`, then `jupyter notebook anomaly_discovery_workshop.ipynb`.

The sample data (the [Tennessee Eastman process](https://doi.org/10.7910/DVN/6C3JR1), a simulated chemical plant: 33 sensor channels, 40 runs without a fault and a record of 20 kinds of fault, 23 MB in all) downloads from inside the notebook.

## Agenda, 90 minutes

| Section | Topic |
|---|---|
| 0 to 1 | your API key, the setup, the first call |
| 2 | the sample data: a chemical plant, its 33 channels, normal runs and faults |
| 3 | Lab 1: cut the recording into windows |
| 4 | Lab 2: fit the agent to normal operation, and write a detector by hand while the fit runs |
| 5 | Lab 3: read the fit, then promote and package the best trial |
| 6 | Lab 4: score each window with the running agent, and when to raise an alarm |
| 7 | Lab 5: which of the 20 faults the agent catches, and the threshold |
| 8 | clean up, and a recap of what to know before you use it |

## Good to know

- The fit takes five minutes or more on the platform, depending on how busy it is. Section 4 starts it and the notebook carries on; section 5 waits for it. A second run of the notebook finds the finished fit and does not wait.
- One live query takes about a second, and a batch session scores a whole file in about a minute.
- A running agent holds a machine on the platform, and those are shared. The notebook takes one only while a cell of Lab 4 is asking the agent, and waits its turn when none is free. Run the last cell (section 8) when you are done.
- Keep your key out of the notebook before sharing it: the setup cell's placeholder is empty on purpose.

## Rebuilding the solution notebooks

The two solution notebooks are generated from the participant notebook, so do not edit them by hand. After changing the participant notebook, run this from the repository root, in the environment described under **Locally** above and with your key exported as `ATAI_API_KEY`:

```
python tools/build_timeseries_solutions.py anomaly_discovery --execute
```

It fills in the five exercises from the solutions the script holds, then runs the result end to end on the platform: a fit, two deployments and about 40 queries, which takes eight minutes or more the first time, depending on how busy the platform is, and three to four once the fit exists. Without `--execute` it writes only the unexecuted solution notebook and makes no requests.
