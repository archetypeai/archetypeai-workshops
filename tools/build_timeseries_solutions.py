"""Build the solution notebooks of a time-series workshop from its participant notebook.

The participant notebook is the single source. This script copies it, replaces each exercise
with its solution, and writes two notebooks next to it (WORKSHOPS below has their names):

    the solution notebook             no outputs
    the executed solution notebook    run top to bottom (--execute)

Run it from the repository root whenever a participant notebook changes, in the Python
environment used to run the workshop locally (see the README next to the notebook), naming
the workshop by its folder under timeseries_workshops/:

    python tools/build_timeseries_solutions.py state_monitoring --execute

--execute runs the solution notebook in that environment's `python3` kernel. It calls the
Archetype AI API and needs ATAI_API_KEY in the environment: about 90 requests and a minute or
two for state_monitoring; a fit, two deployments and about 40 queries for anomaly_discovery,
which takes eight minutes or more the first time, depending on how busy the platform is, and three to four once the fit exists.
--text-only is for a change of wording: it gives the executed notebook the solution's text and
keeps the outputs it has, and stops if a code cell changed since that run.
--clean-copy PATH also writes the participant notebook itself without outputs, for committing.

The script stops with an error if an exercise has no solution here, or a solution here matches
no exercise.
"""
import argparse
import copy
import pathlib
import re
import sys

import nbformat

ROOT = pathlib.Path("timeseries_workshops")

# The metadata the published notebooks carry: a generic kernel name and the Colab settings, as in the vision workshop.
METADATA = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": [], "toc_visible": True}}

KEY_PLACEHOLDER = 'ATAI_API_KEY = ""'                        # where a participant pastes the API key
PASTED_KEY = re.compile(r'(ATAI_API_KEY\s*=\s*")[^"]*(")')     # the same line with a key between the quotes
KEY_FROM_ENVIRONMENT = 'ATAI_API_KEY = __import__("os").environ["ATAI_API_KEY"]'
STUB = "# ===== YOUR CODE HERE ====="                       # an exercise cell that holds only guidance comments
BLOCK = re.compile(r"^[ \t]*# ===== YOUR CODE HERE.*?# ===== END OF YOUR CODE =====[ \t]*(?:\n|\Z)", re.S | re.M)   # guidance inside a written cell

# One solution per exercise, keyed by the number in its "### Exercise N.M" heading.
STATE_MONITORING = {
    "1.1": '''\
for size in (16, 32, 64, 128):
    n = len(log) // size                                                              # whole windows that fit
    mixed = sum(len(set(state[i * size:(i + 1) * size])) > 1 for i in range(n))       # windows that hold more than one state
    print(f"{size:4d} readings: {n:4d} windows, {mixed} mixed")''',

    "2.1": '''\
for how in ("recording", "window"):
    levels = scale(windows, how).mean(axis=2)          # [windows x channels]: each window's level on each channel
    share = levels.var(axis=0)                         # how much the level varies between windows, per channel
    print(f"{how:10s}", dict(zip(CHANNELS, share.round(2).tolist())))''',

    # Exercise 3.1 fills in the first four lines of show_similarity; the rest of that cell is kept.
    "3.1": '''\
    similarity = vectors @ vectors.T                                    # [windows x windows]; for vectors of length 1 this is the cosine similarity
    same_state = window_state[:, None] == window_state[None, :]         # True where the row's window and the column's window have the same state
    not_itself = ~np.eye(len(vectors), dtype=bool)                      # a window compared with itself always scores 1: leave those out
    within, between = similarity[same_state & not_itself].mean(), similarity[~same_state].mean()
''',

    "4.1": '''\
for perplexity in (5, 30):
    draw_map(project(vectors, perplexity), f"perplexity {perplexity}")''',

    "5.1": '''\
for per_state in (1, 2, 3, 5):
    scores = []
    for seed in range(20):
        picked = pick_examples(per_state, seed)
        scores.append(accuracy(classify(vectors, picked), picked))
    print(f"{per_state} per state: average accuracy {np.mean(scores):.3f}, worst of 20 picks {np.min(scores):.3f}")''',
}


def without_outputs(nb):
    """A copy of the notebook as it may be published: no outputs, no run numbers, the published metadata,
    and no API key. A notebook somebody works in has their key pasted into its key cell: it is taken out here,
    so that nothing built from the notebook can carry it."""
    clean = copy.deepcopy(nb)
    for cell in clean.cells:
        if cell.cell_type == "code":
            cell.outputs, cell.execution_count = [], None
            cell.source = PASTED_KEY.sub(r"\1\2", cell.source)
    clean.metadata = nbformat.from_dict(METADATA)
    return clean


ANOMALY_DISCOVERY = {
    "1.1": '''\
for i in range(12, 22):
    after = faulty[starts[i]:starts[i] + WINDOW].sum()            # the readings of window i that come after the start of the fault
    print(f"window {i}: ends at hour {window_hours[i]:.1f}, {after:2d} of {WINDOW} readings after the start, fault window: {is_fault[i]}")''',

    # Exercise 2.1 fills in the rule and its threshold; the rest of that cell, which draws the result, is kept.
    "2.1": '''\
def level_score(windows):
    """One score per window: how far its farthest channel sits from its normal average. windows: [windows x channels x readings]."""
    return np.abs(np.median(windows, axis=2)).max(axis=1)

LEVEL_THRESHOLD = np.quantile(level_score(normal_windows), 0.99)          # only 1% of the normal windows score above this
''',

    "3.1": '''\
caught = matrix.loc["truly anomaly", "agent said anomaly"]                # the anomaly windows the agent called an anomaly
recall = caught / matrix.loc["truly anomaly"].sum()                       # out of all the windows that truly were an anomaly
precision = caught / matrix["agent said anomaly"].sum()                   # out of all the windows the agent called an anomaly
false_alarms = matrix.loc["truly normal", "agent said anomaly"] / matrix.loc["truly normal"].sum()
print(f"recall {recall:.3f}, precision {precision:.3f}, false-alarm rate {false_alarms:.3f}")''',

    "4.1": '''\
for shift in (0, 0.5, 1, 1.5, 2, 3):
    broken = before.copy()                                  # a copy, so that `before` stays as it is
    broken[CHANNELS.index("xmeas_9")] += shift              # the reactor temperature reads `shift` spreads too high
    value, label = score(broken)
    print(f"shift {shift:3.1f}: score {value:.2f}, {label}")
''',

    # Exercise 5.1 comes after the two lines that set up normal_scores and fault_scores, which are kept.
    "5.1": '''\
for threshold in (1.10, 1.15, 1.20, 1.215, 1.25, 1.30, 1.40):
    false_alarms = (normal_scores > threshold).mean()       # the share of the normal windows that would be flagged
    detection = (fault_scores > threshold).mean()           # the share of the fault windows that would be flagged
    print(f"threshold {threshold:.3f}: false alarms {false_alarms:5.1%}, detection {detection:.1%}")
print(f"threshold for 1% false alarms: {np.quantile(normal_scores, 0.99):.3f}")''',
}

# Each workshop: its participant notebook, the names of the two notebooks made from it, the solutions of its exercises,
# how long one cell may run when executed, and what to do if the run stops halfway.
WORKSHOPS = {
    "state_monitoring": {"notebook": ROOT / "state_monitoring" / "newton_state_monitoring_workshop.ipynb",
                         "solution": "newton_state_monitoring_workshop_SOLUTION.ipynb",
                         "executed": "newton_state_monitoring_workshop_SOLUTION_executed.ipynb",
                         "solutions": STATE_MONITORING, "cell_timeout": 900},
    "anomaly_discovery": {"notebook": ROOT / "anomaly_discovery" / "anomaly_discovery_workshop.ipynb",
                          "solution": "SOLUTIONS_anomaly_discovery_workshop.ipynb",
                          "executed": "SOLUTIONS_anomaly_discovery_workshop_executed.ipynb",
                          "solutions": ANOMALY_DISCOVERY, "cell_timeout": 1800,
                          "if_it_stops": "The run may have left a serving deployment up, which holds a machine on the platform. The last cell of the "
                                         "notebook (section 8) removes it in any later run once it is three hours old. To remove it at once, run the "
                                         "solution notebook with EVERYTHING = True in that cell, when no other copy of the notebook is running with the key."},
}


def with_solutions(nb, SOLUTIONS):
    """A copy of the notebook in which every exercise cell holds its solution from SOLUTIONS."""
    solved = without_outputs(nb)
    exercise, used = None, []
    for cell in solved.cells:
        heading = re.match(r"### Exercise (\d+\.\d+)", cell.source)
        if cell.cell_type == "markdown" and heading:
            exercise = heading.group(1)
        if cell.cell_type != "code" or "YOUR CODE HERE" not in cell.source:
            continue
        if exercise not in SOLUTIONS:
            sys.exit(f"Exercise {exercise} has no solution in this script.")
        if cell.source.startswith(STUB):
            cell.source = SOLUTIONS[exercise]
        else:
            cell.source, replaced = BLOCK.subn(lambda _: SOLUTIONS[exercise], cell.source)
            if replaced != 1:
                sys.exit(f"Exercise {exercise}: expected one marked block in its cell, found {replaced}.")
        used.append(exercise)
    unused = sorted(set(SOLUTIONS) - set(used))
    if unused or len(used) != len(set(used)):
        sys.exit(f"Solutions without a matching exercise cell: {unused}; exercises found: {used}.")
    return solved, used


def executed_copy(nb, folder, cell_timeout, if_it_stops):
    """Run the notebook top to bottom in `folder` and return it with its outputs.
    The outputs of the install cell and of the key cell are removed: the first is noise, the second shows part of the API key.
    A key cell that takes a pasted key only is told, for the run, to read the key from the environment. It is told where the key
    is and not what it is, so the key is never in the notebook, and the placeholder is put back afterwards."""
    from nbclient import NotebookClient
    run = copy.deepcopy(nb)
    pasted_only = [cell for cell in run.cells if cell.cell_type == "code" and KEY_PLACEHOLDER in cell.source and "os.environ" not in cell.source]
    for cell in pasted_only:
        cell.source = cell.source.replace(KEY_PLACEHOLDER, KEY_FROM_ENVIRONMENT)
    try:
        NotebookClient(run, timeout=cell_timeout, kernel_name="python3", resources={"metadata": {"path": str(folder)}}).execute()
    except Exception:
        if if_it_stops:
            print(f"\nThe notebook stopped before its end. {if_it_stops}\n", file=sys.stderr)
        raise
    for cell in pasted_only:
        cell.source = cell.source.replace(KEY_FROM_ENVIRONMENT, KEY_PLACEHOLDER)
    for cell in run.cells:
        if cell.cell_type == "code" and (cell.source.startswith("%pip") or "getpass" in cell.source or KEY_PLACEHOLDER in cell.source):
            cell.outputs = []
    run.metadata = nbformat.from_dict({**METADATA, "language_info": run.metadata.get("language_info", METADATA["language_info"])})
    if any("Key loaded" in str(cell.get("outputs")) for cell in run.cells):
        sys.exit("An output still shows the API key line; nothing was written.")
    return run


def with_outputs_of(solved, executed):
    """The solution notebook with the outputs of an executed copy made earlier. Only for a change of text:
    it stops if a code cell is not what was run."""
    ran = [cell for cell in executed.cells if cell.cell_type == "code"]
    fresh = copy.deepcopy(solved)
    code = [cell for cell in fresh.cells if cell.cell_type == "code"]
    if [cell.source for cell in code] != [cell.source for cell in ran]:
        sys.exit("A code cell changed since the executed notebook was made: run it again with --execute.")
    for cell, was in zip(code, ran):
        cell.outputs, cell.execution_count = was.outputs, was.execution_count
    fresh.metadata = executed.metadata
    return fresh


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("workshop", choices=sorted(WORKSHOPS), help="the workshop's folder under timeseries_workshops/")
    parser.add_argument("--execute", action="store_true", help="also run the solution notebook and write the executed copy")
    parser.add_argument("--text-only", action="store_true", help="give the executed notebook the solution's text and keep its outputs")
    parser.add_argument("--clean-copy", metavar="PATH", help="also write the participant notebook without outputs to PATH")
    args = parser.parse_args()
    workshop = WORKSHOPS[args.workshop]
    PARTICIPANT = workshop["notebook"]
    SOLUTION, EXECUTED = PARTICIPANT.with_name(workshop["solution"]), PARTICIPANT.with_name(workshop["executed"])

    participant = nbformat.read(PARTICIPANT, as_version=4)
    solved, used = with_solutions(participant, workshop["solutions"])
    nbformat.validate(solved)
    nbformat.write(solved, SOLUTION)
    print(f"{SOLUTION}: {len(solved.cells)} cells, solutions for exercises {', '.join(used)}")

    if args.clean_copy:
        clean = without_outputs(participant)
        nbformat.validate(clean)
        nbformat.write(clean, args.clean_copy)
        print(f"{args.clean_copy}: the participant notebook without outputs")

    if args.text_only:
        run = with_outputs_of(solved, nbformat.read(EXECUTED, as_version=4))
        nbformat.validate(run)
        nbformat.write(run, EXECUTED)
        print(f"{EXECUTED}: text from the solution, outputs kept")

    if args.execute:
        run = executed_copy(solved, PARTICIPANT.parent, workshop["cell_timeout"], workshop.get("if_it_stops"))
        nbformat.validate(run)
        nbformat.write(run, EXECUTED)
        code = [cell for cell in run.cells if cell.cell_type == "code"]
        print(f"{EXECUTED}: {len(code)} code cells run, {sum(bool(cell.outputs) for cell in code)} with outputs")


if __name__ == "__main__":
    main()
