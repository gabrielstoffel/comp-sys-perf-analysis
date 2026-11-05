# Project working instructions

This repository is the course project for **Computer Systems Performance Analysis**. Treat the class material in [`aulas/`](aulas/README.md) as the project’s working principles, not only as reference notes.

## Required review on every task

For every new prompt and every piece of work in this repository:

1. Before acting, identify which course principles apply to the requested work. Consult [`aulas/REVISAO.md`](aulas/REVISAO.md) and open the relevant class notes when needed.
2. Carry those principles into the work: make the goal and assumptions explicit, choose methods and metrics appropriate to the question, preserve reproducibility and provenance, and present results clearly.
3. Before reporting completion, review the change against the same checklist. Fix applicable issues; if a principle cannot be met, state the concrete limitation and why it applies.
4. In the final response, briefly state which class principles were relevant and what review was performed. For a trivial task where none materially apply, say that and keep the review proportionate.

This review applies to code, experiments, data, analysis, figures, reports, slides, documentation, and project organization. Do not turn it into needless ceremony: apply relevant items, not every item mechanically. User instructions for a particular task take precedence when they explicitly choose a different approach; mention any material trade-off.

## Course principles to preserve

- Define the question and system boundary before choosing a technique or generating results.
- Choose measurement, simulation, or analytical modeling to fit the system’s lifecycle, constraints, available tools, time, and question; validate results where practical.
- Select metrics that represent service outcomes and the study objective. Consider variability, uncertainty, nonredundancy, completeness, and individual versus system-wide effects.
- Use representative, current workloads and explain their selection. Record factors, levels, responses, uncontrolled conditions, and relevant environment details.
- Design experiments systematically. Prefer replication and randomization; consider interactions; avoid pseudo-replication and unstructured one-factor-at-a-time designs when they cannot answer the question.
- Preserve the full reproducibility chain: raw data and metadata, source/configuration/environment, scripts, transformations, analysis, figures, and reported conclusions. Avoid undocumented manual data changes.
- Make plots and reports clear, accurate, self-contained, and honest about scales, units, uncertainty, and limitations. Avoid ambiguity, clutter, misleading axes, and unsupported conclusions.
- Keep notes and decisions traceable; provide links to raw data and identify assumptions or unresolved issues.

The class notes are transcribed/organized from supplied material and may contain errors or historical examples. Verify technical claims against the actual project context; do not treat every slide statement as a universal rule.
